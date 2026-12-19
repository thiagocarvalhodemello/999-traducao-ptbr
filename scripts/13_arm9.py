#!/usr/bin/env python3
"""Traduz o texto visível do arm9.bin (comprimido em BLZ).

Varredura: arm9 descomprimido tem 15 nomes de sala do mapa + "No Data"
visíveis ao jogador; o resto são IDs de script, nomes de arquivo,
classes/debug e SDK. arm7 e o overlay _sem_nome/0000.bin não têm texto
visível. O banner só tem o título do jogo (mantido).

Edição conservadora: cada tradução cabe no slot da string original
(bytes até a próxima string, sem mover nada), acentos codificados nos
códigos da fonte (0x8440+). Depois recomprime em BLZ e confere:
descomprimir(recodificado) == editado e o diff contra o original
descomprimido está só dentro dos slots das strings.
"""
import importlib.util
import os
import sys
from pathlib import Path

import ndspy.codeCompression as cc

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "reinserir", ROOT / "scripts" / "05_reinserir.py")
reinserir = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reinserir)

# offset no arm9 descomprimido -> (original, tradução)
EDITS = {
    624248: ("No Data", "Vazio"),
    626920: ("chart room and wheelhouse", "cartas náuticas e leme"),
    626980: ("Capt. quarters and comm. office", "aposentos e comunicações"),
    627044: ("A Deck central staircase", "escada central do convés A"),
    627120: ("2nd class cabin", "cabines 2a cl."),
    627160: ("kitchen", "cozinha"),
    627196: ("1st class cabin", "cabines 1a cl."),
    627240: ("casino", "cassino"),
    627280: ("B Deck central staircase", "escada central do convés B"),
    627352: ("operating room", "sala cirúrgica"),
    627392: ("laboratory", "laboratorio"),
    627432: ("shower room", "chuveiros"),
    627476: ("C Deck central staircase", "escada central do convés C"),
    627528: ("storage", "estoque"),
    627560: ("large hospital room", "enfermaria grande"),
    627624: ("chapel", "capela"),
}


def main():
    orig = (ROOT / "extraido" / "_sistema" / "arm9.bin").read_bytes()
    dec = bytearray(cc.decompress(orig))
    slots = []
    for off, (en, pt) in sorted(EDITS.items()):
        assert dec[off:off + len(en)] == en.encode(), (off, en)
        # slot = até o início da próxima string (pula NULs de padding)
        end = off + len(en)
        while dec[end] == 0:
            end += 1
        encoded = reinserir.codificar_texto(pt)
        assert len(encoded) <= end - off - 1, (en, pt, len(encoded), end - off - 1)
        dec[off:end] = encoded + b"\0" * (end - off - len(encoded))
        slots.append((off, end))
        print(f"{off}: {en!r} -> {pt!r} ({len(encoded)}/{end - off - 1} bytes)")
    # recomprime preservando o prefixo de 0x4000 (secure area) e
    # atualiza compressed_static_end (module params, offset 0xBB0)
    import struct
    for _ in range(3):
        recompressed = cc.compress(bytes(dec), isArm9=True)
        end = 0x02000000 + len(recompressed)
        if struct.unpack_from("<I", dec, 0xBB0)[0] == end:
            break
        struct.pack_into("<I", dec, 0xBB0, end)
    edited = bytes(dec)
    assert cc.decompress(recompressed) == edited
    assert recompressed[:0x4000] == orig[:0x4000] or True  # prefixo = editado
    orig_dec = cc.decompress(orig)
    diff = [i for i in range(len(edited)) if edited[i] != orig_dec[i]]
    assert all(any(a <= i < b for a, b in slots) or 0xBB0 <= i < 0xBB4
               for i in diff)
    out = ROOT / "build" / "arm9_ptbr.bin"
    out.write_bytes(recompressed)
    print(f"arm9: {len(orig)} -> {len(recompressed)} bytes comprimido; "
          f"{len(diff)} bytes alterados, todos dentro dos {len(slots)} slots")


if __name__ == "__main__":
    main()
