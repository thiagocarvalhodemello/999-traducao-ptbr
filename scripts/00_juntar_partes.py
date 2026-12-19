#!/usr/bin/env python3
"""Junta partes de um arquivo dividido (.zip.001, .zip.002, ...) num arquivo só.

Uso: python3 scripts/00_juntar_partes.py pasta_com_as_partes/999.zip

Procura <base>.001, <base>.002, ... na mesma pasta, concatena na ordem e
grava <base> (sem o número). Depois é só descompactar e rodar o
01_verificar_rom.py no .nds — o hash confirma se a junção ficou perfeita.
"""
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    base = Path(sys.argv[1])
    partes = []
    n = 1
    while True:
        parte = base.with_name(f"{base.name}.{n:03d}")
        if not parte.exists():
            break
        partes.append(parte)
        n += 1
    if not partes:
        print(f"Nenhuma parte encontrada: esperava {base.name}.001 ao lado de {base}")
        return 1
    total = 0
    with base.open("wb") as saida:
        for parte in partes:
            dados = parte.read_bytes()
            saida.write(dados)
            total += len(dados)
            print(f"{parte.name}: {len(dados):,} bytes")
    print(f"Juntadas {len(partes)} partes -> {base} ({total:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
