#!/usr/bin/env python3
"""Reinseridor de textos nos contêineres SIR0 (scr/*.fsb e etc/*.dat).

Formato SIR0 (mapeado em docs/MAPEAMENTO.md):
  +0  magic "SIR0"
  +4  u32 offset do subheader da aplicação
  +8  u32 offset da lista de relocação
  +12 u32 zero
  corpo [16, offset_relocação): bytecode/estruturas + pool de strings
      Shift-JIS terminadas em NUL
  lista de relocação: deltas varint (7 bits, big-endian) dos offsets dos
      campos u32 que contêm ponteiros para dentro do arquivo; termina em
      0x00 e o arquivo é preenchido com 0xAA até múltiplo de 16.

Dois modos de reinserção com tamanho diferente do original:

  append (padrão, o seguro): nenhum byte existente muda de lugar. As
    strings novas vão para um pool acrescentado logo antes da lista de
    relocação; só os valores dos ponteiros que apontavam para a string
    antiga e o campo +8 do header são atualizados. Estruturas, bytecode e
    campos de offset não relocados ficam intactos por construção.
    Exige que cada string substituída seja referenciada por pelo menos um
    ponteiro relocado (provado: todas as strings >5 chars são).

  deslocar (experimental): substitui no lugar, deslocando os bytes
    seguintes e recalculando locais e valores de todos os ponteiros
    relocados e o header. Não corrige eventuais offsets NÃO relocados
    (u16, operandos de bytecode), por isso não é o padrão.

Uso:
  python3 scripts/05_reinserir.py --autoteste
  python3 scripts/05_reinserir.py [--modo append|deslocar]
      lê traducao/textos.tsv (coluna traducao) e grava os arquivos
      alterados em build/reinseridos/, preservando a estrutura.
"""
import csv
import re
import glob
import os
import struct
import sys
from collections import defaultdict

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXT = os.path.join(BASE, "extraido")

# Acentos PT-BR mapeados para códigos SJIS livres (ver 06_fonte.py).
ACENTOS = "áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ"
CODIGO_BASE_ACENTOS = 0x8440
MAPA_ACENTOS = {ch: CODIGO_BASE_ACENTOS + i for i, ch in enumerate(ACENTOS)}


# Tokens de controle no TSV (correção 2026-12-18, ver 04_extrair_textos.py):
# ⑲ = 87 52 quebra de linha interna; ⑳ = 87 53 prefixo de código
# (f0./f1./f2. ênfase, wNN. espera, B? botão, KNN. ícone, C0-C5, S0., n/N, Z);
# │ = 84 A0 separador do debug ⑳C5│. PUA U+E000+ = par indecodificável.
TOKENS_CONTROLE = {"⑲": b"\x87\x52", "⑳": b"\x87\x53", "│": b"\x84\xa0"}
RE_CODIGOS = re.compile(
    r"⑲|⑳(?:f[0-9]\.|w[0-9]+\.|K[0-9]+\.|S[0-9]\.|C[0-9]|B[A-Z]|n|N|Z)"
    r"|▼|【|】|《|》|Ｄ|│")

def codigos_controle(txt: str) -> list:
    """Sequência ordenada de códigos de controle/marcadores de uma string.
    O validador exige paridade exata entre original e tradução."""
    return RE_CODIGOS.findall(txt)


def codificar_texto(txt: str) -> bytes:
    """Texto PT-BR (UTF-8) -> bytes do jogo (Shift-JIS + acentos remapeados
    + tokens de controle ⑲/⑳/│ de volta para 87 52/87 53/84 A0)."""
    out = bytearray()
    for ch in txt:
        if ch in MAPA_ACENTOS:
            out += struct.pack(">H", MAPA_ACENTOS[ch])
        elif ch in TOKENS_CONTROLE:
            out += TOKENS_CONTROLE[ch]
        elif ord(ch) >= 0xF0000:  # PUA suplementar: par original indecodificável
            out += struct.pack(">H", ord(ch) - 0xF0000 + 0x8000)
        elif 0xE080 <= ord(ch) <= 0xE0FF:  # byte solto original
            out += bytes([ord(ch) - 0xE000])
        elif 0xE000 <= ord(ch) <= 0xF8FF:  # PUA cp932 (área de usuário)
            out += ch.encode("cp932")
        else:
            # cp932 primeiro: extensões IBM/NEC (Ｈ etc.) voltam aos bytes
            # originais; p/ o resto cp932 == shift_jis. Erro claro sem código.
            out += ch.encode("cp932")
    return bytes(out)


def decodificar_texto(raw: bytes) -> str:
    inv = {v: k for k, v in MAPA_ACENTOS.items()}
    inv_tok = {v: k for k, v in TOKENS_CONTROLE.items()}
    out, i = [], 0
    while i < len(raw):
        par = raw[i:i + 2]
        if par in inv_tok:
            out.append(inv_tok[par]); i += 2
        elif i + 1 < len(raw) and struct.unpack_from(">H", raw, i)[0] in inv:
            out.append(inv[struct.unpack_from(">H", raw, i)[0]])
            i += 2
        elif raw[i] < 0x80 or 0xA1 <= raw[i] <= 0xDF:
            try: out.append(raw[i:i + 1].decode("shift_jis"))
            except UnicodeDecodeError: out.append(chr(0xE000 + raw[i]))
            i += 1
        elif i + 1 >= len(raw):
            out.append(chr(0xE000 + raw[i])); i += 1
        else:
            txt = None
            for enc in ("shift_jis", "cp932"):
                try:
                    cand = par.decode(enc)
                    if cand.encode(enc) == par:  # só se volta aos mesmos bytes
                        txt = cand; break
                except (UnicodeDecodeError, UnicodeEncodeError):
                    pass
            out.append(txt if txt is not None
                       else chr(0xF0000 + (par[0] << 8 | par[1]) - 0x8000))
            i += 2
    return "".join(out)


# ---------------------------------------------------------------- SIR0 ----
def parse_sir0(d: bytes):
    if d[:4] != b"SIR0":
        raise ValueError("não é SIR0")
    sub, relp = struct.unpack_from("<II", d, 4)
    locs, cur, i = [], 0, relp
    while True:
        b = d[i]
        i += 1
        if b == 0:
            break
        val = b & 0x7F
        while b & 0x80:
            b = d[i]
            i += 1
            val = (val << 7) | (b & 0x7F)
        cur += val
        locs.append(cur)
    return {"sub": sub, "relp": relp, "locs": locs, "lista_fim": i}


def encode_reloc(locs) -> bytes:
    out, prev = bytearray(), 0
    for loc in locs:
        delta = loc - prev
        prev = loc
        if delta <= 0:
            raise ValueError(f"locais de ponteiro não crescentes: {loc}")
        grupos = [delta & 0x7F]
        delta >>= 7
        while delta:
            grupos.append(delta & 0x7F)
            delta >>= 7
        for g in reversed(grupos[1:]):
            out.append(g | 0x80)
        out.append(grupos[0])
    out.append(0)
    return bytes(out)


def montar_sir0(corpo: bytes, locs) -> bytes:
    """corpo = bytes [0, offset_relocação) já com header atualizado."""
    dados = bytearray(corpo)
    dados += encode_reloc(locs)
    while len(dados) % 16:
        dados.append(0xAA)
    return bytes(dados)


def ponteiros(d: bytes, info) -> dict:
    """local -> valor de cada campo ponteiro relocado."""
    return {loc: struct.unpack_from("<I", d, loc)[0] for loc in info["locs"]}


def string_em(d: bytes, offset: int) -> bytes:
    fim = d.index(b"\x00", offset)
    return d[offset:fim]


# ----------------------------------------------------------- reinserção ----
def reinserir(d: bytes, substituicoes: dict, modo: str = "append") -> bytes:
    """substituicoes: {offset_da_string_original: novos_bytes_sem_NUL}"""
    info = parse_sir0(d)
    ptrs = ponteiros(d, info)
    # valida origens
    for off in substituicoes:
        if not (16 <= off < info["relp"]):
            raise ValueError(f"offset fora do corpo: {off}")
        string_em(d, off)  # exige NUL antes do fim do corpo
    if modo == "append":
        return _append(d, info, ptrs, substituicoes)
    if modo == "deslocar":
        return _deslocar(d, info, ptrs, substituicoes)
    raise ValueError(modo)


def _append(d, info, ptrs, subs):
    referenciadas = set(ptrs.values())
    sem_ref = [o for o in subs if o not in referenciadas]
    if sem_ref:
        raise ValueError(f"strings sem ponteiro relocado (append impossível): {sem_ref[:5]}")
    corpo = bytearray(d[:info["relp"]])
    novos_enderecos = {}
    for off in sorted(subs):
        novos_enderecos[off] = len(corpo)
        corpo += subs[off] + b"\x00"
    # atualiza valores dos ponteiros que apontavam para strings substituídas
    for loc, val in ptrs.items():
        if val in novos_enderecos:
            struct.pack_into("<I", corpo, loc, novos_enderecos[val])
    # header: +8 passa a apontar para a lista após o pool novo (+4 não muda)
    struct.pack_into("<I", corpo, 8, len(corpo))
    return montar_sir0(bytes(corpo), info["locs"])


def _deslocar(d, info, ptrs, subs):
    # intervalos substituídos [off, off+len_original+1) incluindo o NUL
    intervalos = sorted(
        (off, off + len(string_em(d, off)) + 1, subs[off] + b"\x00")
        for off in subs
    )
    for (a1, b1, _), (a2, b2, _) in zip(intervalos, intervalos[1:]):
        if a2 < b1:
            raise ValueError("substituições sobrepostas")

    def mapear(pos):
        """offset antigo -> novo (posições dentro de string substituída
        são ancoradas no início dela)."""
        desloc = 0
        for a, b, novo in intervalos:
            if pos >= b:
                desloc += len(novo) - (b - a)
            elif pos > a:
                return a + desloc
            else:
                break
        return pos + desloc

    corpo = bytearray()
    cursor = 0
    for a, b, novo in intervalos:
        corpo += d[cursor:a]
        corpo += novo
        cursor = b
    corpo += d[cursor:info["relp"]]
    novos_locs = []
    for loc, val in ptrs.items():
        if any(a < loc < b for a, b, _ in intervalos):
            raise ValueError(f"campo ponteiro dentro de string substituída: {loc}")
        novo_loc = mapear(loc)
        novos_locs.append(novo_loc)
        # valor 0 (nulo) e valores que apontam para fora do corpo não mudam
        if 16 <= val < info["relp"] or val in (info["sub"], info["relp"]):
            struct.pack_into("<I", corpo, novo_loc, mapear(val) if val < info["relp"] else len(corpo))
    struct.pack_into("<I", corpo, 8, len(corpo))
    return montar_sir0(bytes(corpo), novos_locs)


# -------------------------------------------------------------- validação ----
def validar(original: bytes, novo: bytes, subs: dict, modo: str) -> dict:
    """Validação estrutural independente do caminho de construção."""
    io, inovo = parse_sir0(original), parse_sir0(novo)
    po, pn = ponteiros(original, io), ponteiros(novo, inovo)
    assert len(novo) % 16 == 0, "tamanho não é múltiplo de 16"
    assert set(novo[inovo["lista_fim"]:]) <= {0xAA}, "padding final não é 0xAA"
    assert encode_reloc(inovo["locs"]) == novo[inovo["relp"]:inovo["lista_fim"]], \
        "lista de relocação não re-codifica igual"
    assert len(po) == len(pn), "número de ponteiros mudou"
    for loc, val in pn.items():
        assert loc + 4 <= inovo["relp"], f"campo ponteiro fora do corpo: {loc}"
        assert val <= inovo["relp"], f"ponteiro aponta para fora do corpo: {loc}->{val}"

    # textos-alvo na ordem dos campos ponteiro
    def alvos(d, ptrs, relp):
        out = []
        for loc in sorted(ptrs):
            v = ptrs[loc]
            fim = d.find(b"\x00", v, relp) if 16 <= v < relp else -1
            out.append(d[v:fim] if fim >= 0 else None)
        return out

    ao, an = alvos(original, po, io["relp"]), alvos(novo, pn, inovo["relp"])
    trocados = 0
    for (loc_o, val_o), texto_o, texto_n in zip(sorted(po.items()), ao, an):
        if val_o in subs:
            assert texto_n == subs[val_o], f"string substituída não confere @{val_o}"
            trocados += 1
        elif texto_o is not None and len(texto_o) > 5:
            # alvo que era string de verdade e não foi substituído: preservado
            assert texto_n == texto_o, f"string não substituída alterada @{val_o}"
    if modo == "append":
        assert io["locs"] == inovo["locs"], "locais de ponteiro mudaram no append"
        assert io["sub"] == inovo["sub"], "subheader mudou de lugar no append"
        # prefixo original intacto, exceto header+8 e ponteiros p/ substituídas
        difs = [i for i in range(io["relp"]) if original[i] != novo[i]]
        permitidos = set(range(8, 12))
        for loc, val in po.items():
            if val in subs:
                permitidos.update(range(loc, loc + 4))
        assert set(difs) <= permitidos, f"bytes inesperados alterados: {difs[:10]}"
    return {"ponteiros": len(pn), "campos_para_substituidas": trocados,
            "tamanho_original": len(original), "tamanho_novo": len(novo)}


# --------------------------------------------------------------- autoteste ----
def _strings_do_tsv():
    por_arquivo = defaultdict(list)
    with open(os.path.join(BASE, "traducao", "textos.tsv"), encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            por_arquivo[r["arquivo"]].append((int(r["offset"]), r["original"]))
    return por_arquivo


def autoteste() -> int:
    por_arquivo = _strings_do_tsv()
    arquivos = sorted(glob.glob(os.path.join(EXT, "scr", "*.fsb")) +
                      glob.glob(os.path.join(EXT, "etc", "*.dat")))
    sir0 = nao_sir0 = 0
    total_subs = total_ptr = 0
    for caminho in arquivos:
        rel = os.path.relpath(caminho, EXT)
        d = open(caminho, "rb").read()
        if d[:4] != b"SIR0":
            nao_sir0 += 1
            print(f"  (não SIR0, ignorado: {rel})")
            continue
        sir0 += 1
        # 1) identidade: reconstruir sem substituições = byte a byte
        ident = reinserir(d, {}, "append")
        assert ident == d, f"identidade append difere: {rel}"
        assert reinserir(d, {}, "deslocar") == d, f"identidade deslocar difere: {rel}"
        # strings reais (>5 chars): provado que todas têm ponteiro
        reais = [(o, t) for o, t in por_arquivo.get(rel, []) if len(t) > 5]
        if not reais:
            continue
        for nome, fabrica in (
            ("longa", lambda t: (t[:-1] + " [teste de expansao 0123456789]▼")
             if t.endswith("▼") else t + " [teste de expansao 0123456789]"),
            ("curta", lambda t: t[:max(1, len(t) // 2)] + ("▼" if t.endswith("▼") else "")),
        ):
            subs = {o: codificar_texto(fabrica(t)) for o, t in reais}
            for modo in ("append", "deslocar"):
                novo = reinserir(d, subs, modo)
                v = validar(d, novo, subs, modo)
                # validar() já confere byte a byte cada string substituída
                # (incl. o marcador ▼) e as não substituídas
                total_ptr += v["ponteiros"]
            total_subs += len(subs)
    print(f"autoteste OK: {sir0} arquivos SIR0 ({nao_sir0} não-SIR0 ignorado), "
          f"identidade byte a byte nos dois modos; "
          f"{total_subs} substituições fictícias (longa+curta) validadas "
          f"em append e deslocar")
    return 0


def aplicar_tsv(modo: str) -> int:
    por_arquivo = defaultdict(dict)
    with open(os.path.join(BASE, "traducao", "textos.tsv"), encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["traducao"].strip():
                por_arquivo[r["arquivo"]][int(r["offset"])] = codificar_texto(r["traducao"])
    if not por_arquivo:
        print("nenhuma tradução preenchida no TSV ainda")
        return 0
    saida_base = os.path.join(BASE, "build", "reinseridos")
    for rel, subs in sorted(por_arquivo.items()):
        d = open(os.path.join(EXT, rel), "rb").read()
        novo = reinserir(d, subs, modo)
        validar(d, novo, subs, modo)
        destino = os.path.join(saida_base, rel)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        open(destino, "wb").write(novo)
        print(f"{rel}: {len(subs)} strings reinseridas ({len(d)} -> {len(novo)} bytes)")
    return 0


if __name__ == "__main__":
    if "--autoteste" in sys.argv:
        raise SystemExit(autoteste())
    modo = "append"
    if "--modo" in sys.argv:
        modo = sys.argv[sys.argv.index("--modo") + 1]
    raise SystemExit(aplicar_tsv(modo))
