#!/usr/bin/env python3
"""Reempacota um .nds a partir da ROM original + arquivos de uma pasta.

Uso: .venv/bin/python scripts/03_reempacotar.py original/jogo.nds extraido/ build/jogo_ptbr.nds

Parte da ROM original (cabeçalho e estrutura são mantidos) e substitui cada
arquivo interno pelo conteúdo correspondente na pasta (mesmos caminhos da
extração; overlays sem nome em _sem_nome/NNNN.bin). Se existirem
_sistema/arm9.bin, _sistema/arm7.bin ou _sistema/banner.bin editados, eles
também são aplicados. Serve para o build de identidade (Fase 4) e para o
build traduzido final.
"""
import sys
from pathlib import Path

import ndspy.rom


def caminho_do_arquivo(rom, indice: int) -> str:
    nome = rom.filenames.filenameOf(indice)
    return nome if nome else f"_sem_nome/{indice:04d}.bin"


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    rom_path, pasta, saida = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))

    sistema = pasta / "_sistema"
    if (sistema / "arm9.bin").exists():
        rom.arm9 = (sistema / "arm9.bin").read_bytes()
    if (sistema / "arm7.bin").exists():
        rom.arm7 = (sistema / "arm7.bin").read_bytes()
    if (sistema / "banner.bin").exists():
        rom.iconBanner = (sistema / "banner.bin").read_bytes()

    substituidos = 0
    faltando = []
    for indice in range(len(rom.files)):
        rel = caminho_do_arquivo(rom, indice)
        caminho = pasta / rel
        if caminho.exists():
            rom.files[indice] = caminho.read_bytes()
            substituidos += 1
        else:
            faltando.append(rel)

    saida.parent.mkdir(parents=True, exist_ok=True)
    rom.saveToFile(str(saida))
    print(f"Gerado {saida} ({saida.stat().st_size:,} bytes); "
          f"{substituidos} arquivos substituídos a partir de {pasta}/")
    if faltando:
        print(f"Aviso: {len(faltando)} arquivos não estavam na pasta e foram "
              f"mantidos como no original (ex.: {', '.join(faltando[:5])})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
