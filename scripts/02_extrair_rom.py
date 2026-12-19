#!/usr/bin/env python3
"""Extrai todos os arquivos internos de um .nds para a pasta extraido/.

Uso: .venv/bin/python scripts/02_extrair_rom.py original/jogo.nds [pasta_saida]

Salva cada arquivo do sistema de arquivos do DS no caminho dele (ex.:
scr/..., etc/...). Arquivos sem nome na tabela (tipicamente overlays do
executável) vão para _sem_nome/NNNN.bin, pelo índice. As partes estruturais
(arm9.bin, arm7.bin, tabelas de overlay, banner) vão para _sistema/.
Gera INVENTARIO.txt com caminho e tamanho de tudo — base do mapeamento.
"""
import sys
from pathlib import Path

import ndspy.rom


def caminho_do_arquivo(rom, indice: int) -> str:
    nome = rom.filenames.filenameOf(indice)
    return nome if nome else f"_sem_nome/{indice:04d}.bin"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    rom_path = Path(sys.argv[1])
    saida = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("extraido")
    saida.mkdir(parents=True, exist_ok=True)

    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))

    sistema = saida / "_sistema"
    sistema.mkdir(exist_ok=True)
    (sistema / "arm9.bin").write_bytes(rom.arm9)
    (sistema / "arm7.bin").write_bytes(rom.arm7)
    if rom.arm9OverlayTable:
        (sistema / "y9.bin").write_bytes(rom.arm9OverlayTable)
    if rom.arm7OverlayTable:
        (sistema / "y7.bin").write_bytes(rom.arm7OverlayTable)
    if rom.iconBanner:
        (sistema / "banner.bin").write_bytes(rom.iconBanner)

    linhas = []
    total = 0
    for indice, conteudo in enumerate(rom.files):
        rel = caminho_do_arquivo(rom, indice)
        destino = saida / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(conteudo)
        linhas.append(f"{rel}\t{len(conteudo)}")
        total += len(conteudo)

    linhas.sort()
    (saida / "INVENTARIO.txt").write_text(
        "\n".join(linhas) + f"\n\nTotal: {len(linhas)} arquivos, {total:,} bytes\n",
        encoding="utf-8",
    )
    print(f"Extraídos {len(linhas)} arquivos ({total:,} bytes) para {saida}/")
    print(f"Inventário em {saida}/INVENTARIO.txt; partes do sistema em {sistema}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
