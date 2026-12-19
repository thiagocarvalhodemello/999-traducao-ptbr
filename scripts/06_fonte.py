#!/usr/bin/env python3
"""Decodifica as fontes etc/kanji_*.dat, acrescenta os glifos acentuados
PT-BR e gera folha de prova PNG.

Formato (mapeado em docs/MAPEAMENTO.md): contêiner SIR0.
  corpo [16, subheader): entradas de glifo em sequência, cada uma:
    +0 u16 código do caractere (ASCII ou Shift-JIS big-endian)
    +2 u8  bearing esquerdo (0 na maioria; 1-2 na itálica)
    +3 u8  deslocamento vertical do topo do bitmap na célula
    +4 i8  ajuste fino (252=-4 na maioria dos ASCII de n/b; 0 nos símbolos)
    +5 u8  altura do bitmap em linhas
    +6 u8  avanço horizontal (largura variável: tinta + ~1)
    +7 u8  altura de referência da célula/linha
    +8 bitmap: altura linhas de u16 LE, bit0 = pixel mais à esquerda
  subheader: u32 contagem, u32 1, u32 modo, u32 ponteiro p/ 16,
    seguido de contagem x u16 com o offset de cada entrada em unidades
    de 2 bytes a partir do offset 16. Entradas ordenadas por código.
  lista de relocação SIR0 com 3 ponteiros: header+4, header+8, subheader+12.

Acentos: á à â ã é ê í ó ô õ ú ç + maiúsculas (24 glifos) mapeados para os
códigos SJIS livres 0x8440-0x8457 (bloco cirílico, sem uso nos textos e
ausente das 4 fontes), inseridos em ordem crescente de código. Cada glifo
novo copia a letra-base da própria fonte e acrescenta o sinal desenhado
no mesmo peso (1px; 2px onde a base é negrito).

Uso:
  python3 scripts/06_fonte.py --autoteste
  python3 scripts/06_fonte.py
      grava build/fontes/kanji_*.dat (com acentos) e
      build/folha_prova_fontes.png (local apenas; contém glifos originais)
"""
import os
import struct
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXT = os.path.join(BASE, "extraido", "etc")
FONTES = ["kanji_n", "kanji_b", "kanji_i", "kanji_s"]
ACENTOS = "áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ"
CODIGO_BASE = 0x8440
BASE_DE = dict(zip(ACENTOS, "aaaaeeioooucAAAAEEIOOOUC"))
SINAL_DE = dict(zip(ACENTOS, "agudo grave circunflexo til agudo circunflexo agudo "
                             "agudo circunflexo til agudo cedilha".split() +
                    "agudo grave circunflexo til agudo circunflexo agudo "
                    "agudo circunflexo til agudo cedilha".split()))


# ------------------------------------------------------------------ fonte ----
class Glifo:
    __slots__ = ("codigo", "bearing", "topo", "ajuste", "avanco", "celula", "linhas")

    def __init__(self, codigo, bearing, topo, ajuste, avanco, celula, linhas):
        self.codigo, self.bearing, self.topo, self.ajuste = codigo, bearing, topo, ajuste
        self.avanco, self.celula, self.linhas = avanco, celula, list(linhas)

    @property
    def altura(self):
        return len(self.linhas)

    @property
    def largura_tinta(self):
        return max([v.bit_length() for v in self.linhas] + [0])

    def serializar(self) -> bytes:
        hdr = struct.pack("<HBBbBBB", self.codigo, self.bearing, self.topo,
                          self.ajuste, self.altura, self.avanco, self.celula)
        return hdr + b"".join(struct.pack("<H", v) for v in self.linhas)

    def copia(self, codigo=None):
        return Glifo(codigo or self.codigo, self.bearing, self.topo, self.ajuste,
                     self.avanco, self.celula, self.linhas)


def parse_fonte(d: bytes):
    assert d[:4] == b"SIR0"
    sub, relp = struct.unpack_from("<II", d, 4)
    cnt, um, modo, ptr = struct.unpack_from("<IIII", d, sub)
    offs = [struct.unpack_from("<H", d, sub + 16 + 2 * i)[0] for i in range(cnt)]
    glifos = []
    for o in offs:
        pos = 16 + 2 * o
        codigo, bearing, topo, ajuste, altura, avanco, celula = \
            struct.unpack_from("<HBBbBBB", d, pos)
        linhas = [struct.unpack_from("<H", d, pos + 8 + 2 * r)[0] for r in range(altura)]
        glifos.append(Glifo(codigo, bearing, topo, ajuste, avanco, celula, linhas))
    meta = {"sub": sub, "relp": relp, "um": um, "modo": modo, "ptr": ptr}
    return glifos, meta


def _encode_reloc(locs) -> bytes:
    out, prev = bytearray(), 0
    for loc in locs:
        delta, prev = loc - prev, loc
        grupos = [delta & 0x7F]
        delta >>= 7
        while delta:
            grupos.append(delta & 0x7F)
            delta >>= 7
        for g in reversed(grupos[1:]):
            out.append(g | 0x80)
        out.append(grupos[0])
    return bytes(out) + b"\x00"


def montar_fonte(glifos, meta) -> bytes:
    glifos = sorted(glifos, key=lambda g: g.codigo)
    corpo = bytearray(b"SIR0" + b"\x00" * 12)
    offs = []
    for g in glifos:
        assert (len(corpo) - 16) % 2 == 0
        offs.append((len(corpo) - 16) // 2)
        corpo += g.serializar()
    while len(corpo) % 4:  # subheader alinhado a 4, preenchido com 0xAA
        corpo.append(0xAA)
    sub = len(corpo)
    corpo += struct.pack("<IIII", len(glifos), meta["um"], meta["modo"], 16)
    for o in offs:
        corpo += struct.pack("<H", o)
    while len(corpo) % 16:  # lista de relocação alinhada a 16
        corpo.append(0xAA)
    relp = len(corpo)
    struct.pack_into("<II", corpo, 4, sub, relp)
    dados = bytes(corpo) + _encode_reloc([4, 8, sub + 12])
    while len(dados) % 16:
        dados += b"\xaa"
    return dados


# --------------------------------------------------------------- acentos ----
# sinais em grade de 2 linhas, desenhados com o peso da fonte (1 ou 2 px)
SINAIS = {
    "agudo":       [".##", "##."],
    "grave":       ["##.", ".##"],
    "circunflexo": [".#.", "#.#"],
    "til":         ["##..#", ".##.."],
    "cedilha":     [".#.", ".#.", "##."],  # abaixo da base
}


def _peso(base: Glifo) -> int:
    """2 se os traços verticais da base têm 2px (negrito), senão 1."""
    # conta pixels da linha com mais tinta vs largura: negrito enche mais
    cheias = [bin(v).count("1") for v in base.linhas]
    return 2 if cheias and max(cheias) >= base.largura_tinta else 1


def glifo_acentuado(base: Glifo, codigo: int, sinal: str) -> Glifo:
    g = base.copia(codigo)
    padrao = SINAIS[sinal]
    peso = _peso(base)
    larg_sinal = len(padrao[0])
    # centraliza o sinal na tinta da base (mínimo x=0)
    x0 = max(0, (base.largura_tinta - larg_sinal) // 2)
    linhas_sinal = []
    for linha in padrao:
        bits = 0
        for i, ch in enumerate(linha):
            if ch == "#":
                for k in range(peso):
                    bits |= 1 << (x0 + i + k)
        linhas_sinal.append(bits)
    if sinal == "cedilha":
        # usa a linha em branco final da base + estende abaixo
        linhas = list(g.linhas)
        while linhas and linhas[-1] == 0:
            linhas.pop()
        g.linhas = linhas + linhas_sinal + [0]
        g.celula = base.celula + 1  # como os descendentes (g, p, q, y)
    elif base.codigo == ord("i"):
        # í: o acento substitui o ponto do i, sem deslocar a haste
        linhas = list(g.linhas)
        linhas[0] = linhas_sinal[0]
        if len(linhas) > 1:
            linhas[1] = linhas_sinal[1]
        g.linhas = linhas
    else:
        # sinal acima: sobe o topo 2px quando há espaço na célula;
        # sem espaço (maiúsculas da kanji_s, topo=0), a base desce 2px
        # (provisório: conferir no teste visual em jogo)
        g.linhas = linhas_sinal + list(g.linhas)
        if g.topo >= 2:
            g.topo -= 2
        else:
            g.celula = base.celula + (2 - g.topo)
            g.topo = 0
    # avanço cobre a tinta do sinal, mantendo o respiro de ~1px
    g.avanco = max(base.avanco, max(v.bit_length() for v in g.linhas) + 1)
    return g


def fonte_com_acentos(nome: str):
    d = open(os.path.join(EXT, nome + ".dat"), "rb").read()
    glifos, meta = parse_fonte(d)
    por_codigo = {g.codigo: g for g in glifos}
    novos = []
    for i, ch in enumerate(ACENTOS):
        base = por_codigo[ord(BASE_DE[ch])]
        novos.append(glifo_acentuado(base, CODIGO_BASE + i, SINAL_DE[ch]))
    return d, glifos, meta, novos


# ------------------------------------------------------------ folha prova ----
def folha_prova(caminho_png: str):
    from PIL import Image, ImageDraw
    escala, cel_w, cel_h = 3, 22, 30
    colunas = 16
    imagens = []
    for nome in FONTES:
        _, glifos, _, novos = fonte_com_acentos(nome)
        todos = sorted(glifos + novos, key=lambda g: g.codigo)
        linhas_n = (len(todos) + colunas - 1) // colunas
        img = Image.new("RGB", (colunas * cel_w * escala,
                                (linhas_n * cel_h + 14) * escala), "white")
        dr = ImageDraw.Draw(img)
        dr.text((4, 2), nome, fill="black")
        for i, g in enumerate(todos):
            cx, cy = (i % colunas) * cel_w, 14 + (i // colunas) * cel_h
            cor = "red" if g.codigo >= CODIGO_BASE and g.codigo < CODIGO_BASE + 24 else "black"
            for r, bits in enumerate(g.linhas):
                for b in range(16):
                    if bits >> b & 1:
                        x, y = (cx + 2 + b) * escala, (cy + g.topo + r) * escala
                        dr.rectangle([x, y, x + escala - 1, y + escala - 1], fill=cor)
            dr.text(((cx + 2) * escala, (cy + cel_h - 9) * escala),
                    f"{g.codigo:04x}", fill="gray")
        imagens.append(img)
    largura = max(i.width for i in imagens)
    altura = sum(i.height for i in imagens)
    folha = Image.new("RGB", (largura, altura), "white")
    y = 0
    for img in imagens:
        folha.paste(img, (0, y))
        y += img.height
    folha.save(caminho_png)


def amostra(caminho_png: str):
    """Frase de teste renderizada com métricas da kanji_n (novos glifos)."""
    from PIL import Image, ImageDraw
    _, glifos, _, novos = fonte_com_acentos("kanji_n")
    por_codigo = {g.codigo: g for g in glifos + novos}
    mapa = {ch: CODIGO_BASE + i for i, ch in enumerate(ACENTOS)}
    textos = ["ÁÉÍÓÚ ÂÊÔ ÃÕ À Ç", "áéíóú âêô ãõ à ç",
              "Traduções: TheNobre", "Ação e coração, você já viu?"]
    escala = 4
    img = Image.new("RGB", (720, len(textos) * 22 * escala), "white")
    dr = ImageDraw.Draw(img)
    for li, texto in enumerate(textos):
        x = 8
        for ch in texto:
            codigo = mapa.get(ch, ord(ch))
            g = por_codigo[codigo]
            for r, bits in enumerate(g.linhas):
                for b in range(16):
                    if bits >> b & 1:
                        px, py = (x + b) * escala, (li * 22 + 4 + g.topo + r) * escala
                        dr.rectangle([px, py, px + escala - 1, py + escala - 1], fill="black")
            x += g.avanco
    img.save(caminho_png)


# --------------------------------------------------------------- autoteste ----
def autoteste() -> int:
    for nome in FONTES:
        d, glifos, meta, novos = fonte_com_acentos(nome)
        # 1) identidade: remontar a fonte original = byte a byte
        assert montar_fonte(glifos, meta) == d, f"identidade difere: {nome}"
        # 2) com acentos: estrutura válida
        dados = montar_fonte(glifos + novos, meta)
        gl2, meta2 = parse_fonte(dados)
        codigos = [g.codigo for g in gl2]
        assert codigos == sorted(codigos) and len(set(codigos)) == len(codigos)
        assert len(gl2) == len(glifos) + 24
        assert all(any(g.linhas) for g in novos), f"glifo vazio em {nome}"
        # tinta da base preservada nos novos (deslocada, sem perda)
        por_codigo = {g.codigo: g for g in glifos}
        for i, ch in enumerate(ACENTOS):
            base, novo = por_codigo[ord(BASE_DE[ch])], novos[i]
            tinta_base = sum(bin(v).count("1") for v in base.linhas)
            tinta_novo = sum(bin(v).count("1") for v in novo.linhas)
            if ch == "í":
                assert tinta_novo >= tinta_base - 1  # ponto substituído
            else:
                assert tinta_novo > tinta_base, f"sinal sem tinta: {nome} {ch}"
        print(f"{nome}: {len(glifos)} glifos, identidade OK; "
              f"com acentos {len(gl2)} glifos, {len(d)} -> {len(dados)} bytes")
    print("autoteste de fonte OK nas 4 fontes")
    return 0


def gerar() -> int:
    saida = os.path.join(BASE, "build", "fontes")
    os.makedirs(saida, exist_ok=True)
    for nome in FONTES:
        _, glifos, meta, novos = fonte_com_acentos(nome)
        dados = montar_fonte(glifos + novos, meta)
        open(os.path.join(saida, nome + ".dat"), "wb").write(dados)
        print(f"build/fontes/{nome}.dat: {len(glifos) + 24} glifos, {len(dados)} bytes")
    folha_prova(os.path.join(BASE, "build", "folha_prova_fontes.png"))
    amostra(os.path.join(BASE, "build", "amostra_acentos.png"))
    print("build/folha_prova_fontes.png e build/amostra_acentos.png geradas (locais)")
    return 0


if __name__ == "__main__":
    if "--autoteste" in sys.argv:
        raise SystemExit(autoteste())
    raise SystemExit(gerar())
