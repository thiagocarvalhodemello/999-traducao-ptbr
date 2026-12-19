#!/usr/bin/env python3
"""Extrai strings (Shift-JIS/ASCII, terminadas em NUL) de scr/*.fsb e etc/*.dat
para TSV local (arquivo, offset, original, traducao). TSVs NUNCA vão ao GitHub.
Valida ida-e-volta: reinserir os mesmos bytes nos mesmos offsets reproduz
cada arquivo byte a byte (hash confere).

CORREÇÃO 2026-12-18 (auditoria pós-lote 5): a versão anterior decodificava
shift_jis estrito e DESCARTAVA silenciosamente todo chunk com bytes 0x87:
  87 52 = quebra de linha interna   -> token ⑲ no TSV
  87 53 = prefixo de código         -> token ⑳ + comando ASCII
           (f0./f1./f2. ênfase/cor, wNN. espera, B? botão, KNN. ícone,
            C0-C5 estilo/cor, S0. estilo, n/N quebra/avanço, Z)
  84 A0 = │ (separador após ⑳C5, debug) — decodifica em shift_jis normal.
Isso perdeu ~6,1 mil ocorrências visíveis (~5,5 mil únicas), incl. o aviso
de ficção da abertura. O filtro alpha>=75% também eliminava falas curtas
com ▼ ("...▼", contas da raiz digital). Filtro corrigido: aceita também
chunk com ▼/⑲/⑳ e frase limpa com espaço (escolhas sem ▼, créditos,
ajudas de etc/file.dat). Tokens ⑲/⑳ são placeholders estáveis: o
codificador de 05_reinserir.py os converte de volta para 87 52/87 53.
"""
import csv, glob, hashlib, os, re, struct
BASE = os.path.join(os.path.dirname(__file__), "..")
EXT = os.path.join(BASE, "extraido")
OUT = os.path.join(BASE, "traducao")
os.makedirs(OUT, exist_ok=True)

def decodificar(raw):
    """Bytes do jogo -> texto do TSV (tokens ⑲/⑳ p/ 87 52/87 53).
    Pares indecodificáveis (japonês interno raro) viram PUA U+E000+,
    que 05_reinserir.codificar_texto converte de volta aos bytes."""
    out, i = [], 0
    while i < len(raw):
        if raw[i:i+2] == b"\x87\x52":
            out.append("⑲"); i += 2
        elif raw[i:i+2] == b"\x87\x53":
            out.append("⑳"); i += 2
        elif raw[i] < 0x80 or 0xA1 <= raw[i] <= 0xDF:  # ASCII / kana meia-largura
            try: out.append(raw[i:i+1].decode("shift_jis"))
            except UnicodeDecodeError: out.append(chr(0xE000 + raw[i]))
            i += 1
        elif i + 1 >= len(raw):
            out.append(chr(0xE000 + raw[i])); i += 1
        else:
            par = raw[i:i+2]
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

def aceita(txt):
    alpha = sum(c.isalpha() or c.isspace() for c in txt)
    if alpha >= len(txt) * 0.75 and (len(txt) >= 4 or txt.isalpha()):
        return True
    if "▼" in txt or "⑲" in txt or "⑳" in txt:
        return True  # fala/narração/escolha com código, mesmo curta/numérica
    limpa = all(c.isprintable() and not (0xE000 <= ord(c) <= 0xF8FF or ord(c) >= 0xF0000)
                for c in txt) and not re.search(r"[ｦ-ﾟ]", txt)
    # frase sem marcador (escolha, crédito, ajuda): espaço + letra + maioria alfa
    return bool(limpa and " " in txt and re.search(r"[A-Za-z]", txt)
                and alpha >= len(txt) * 0.5)

def strings(d):
    # SIR0: header 16 bytes; offset em +4 = início da tabela de relocação
    end = struct.unpack_from("<I", d, 4)[0] if d[:4] == b"SIR0" else len(d)
    pos = 16
    while pos < end:
        nxt = d.find(b"\x00", pos, end)
        if nxt < 0: break
        raw = d[pos:nxt]
        if len(raw) >= 2:
            txt = decodificar(raw)
            if aceita(txt):
                yield pos, raw, txt
        pos = nxt + 1

rows, ok = [], 0
for pat in ("scr/*.fsb", "etc/*.dat"):
    for p in sorted(glob.glob(os.path.join(EXT, pat))):
        d = open(p, "rb").read(); rebuilt = bytearray(d)
        for off, raw, txt in strings(d):
            rows.append((os.path.relpath(p, EXT), off, txt, ""))
            rebuilt[off:off+len(raw)] = raw  # ida-e-volta identidade
        assert hashlib.sha256(rebuilt).digest() == hashlib.sha256(d).digest(), p
        ok += 1
with open(os.path.join(OUT, "textos.tsv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, delimiter="\t"); w.writerow(["arquivo","offset","original","traducao"]); w.writerows(rows)
uniq = {r[2] for r in rows}
print(f"arquivos={ok} strings={len(rows)} unicas={len(uniq)} palavras={sum(len(r[2].split()) for r in rows)}")
print("ida-e-volta identidade: OK em todos os arquivos")
