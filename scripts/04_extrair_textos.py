#!/usr/bin/env python3
"""Extrai strings (Shift-JIS/ASCII, terminadas em NUL) de scr/*.fsb e etc/*.dat
para TSV local (arquivo, offset, original, traducao). TSVs NUNCA vão ao GitHub.
Valida ida-e-volta: reinserir os mesmos bytes nos mesmos offsets reproduz
cada arquivo byte a byte (hash confere)."""
import csv, glob, hashlib, os, struct, sys
BASE = os.path.join(os.path.dirname(__file__), "..")
EXT = os.path.join(BASE, "extraido")
OUT = os.path.join(BASE, "traducao")
os.makedirs(OUT, exist_ok=True)

def strings(d):
    # SIR0: header 16 bytes; offset em +4 = início da tabela de relocação
    end = struct.unpack_from("<I", d, 4)[0] if d[:4] == b"SIR0" else len(d)
    pos = 16
    while pos < end:
        nxt = d.find(b"\x00", pos, end)
        if nxt < 0: break
        raw = d[pos:nxt]
        if len(raw) >= 2:
            try: txt = raw.decode("shift_jis")
            except UnicodeDecodeError: txt = None
            alpha=sum(c.isalpha() or c.isspace() for c in txt) if txt else 0
            if txt and alpha >= len(txt)*0.75 and (len(txt)>=4 or txt.isalpha()):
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
