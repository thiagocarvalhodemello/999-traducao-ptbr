#!/usr/bin/env python3
"""Monta a ROM de teste 2 (texto 100% + fontes + texturas) e o patch.

Junta build/reinseridos/ (texto), build/fontes/ (acentos) e
build/texturas/ (interface redesenhada) em build/teste2_arquivos/,
reempacota com 03_reempacotar.py, gera o patch xdelta e valida
aplicando numa cópia limpa da ROM original (resultado byte a byte).
Zip final só com patch + LEIA-ME-TESTE2.txt.
"""
import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "original" / "999_usa.nds"
STAGE = ROOT / "build" / "teste2_arquivos"
ROM = ROOT / "build" / "999_teste2.nds"
PATCH = ROOT / "build" / "999_teste2_ptbr.xdelta"
ZIP = ROOT.parent / "your_files" / "999_teste2_ptbr.zip"

LEIA_ME = """999 - Nine Hours, Nine Persons, Nine Doors (DS) - TESTE 2 em PT-BR
Traduções: TheNobre

Este é um patch de TESTE: texto completo traduzido, fontes com acentos
e menus/botões redesenhados. Ainda não é a versão final.

COMO APLICAR
1. Você precisa da ROM original americana (USA), arquivo .nds.
   CRC32 esperado: D7F85F15
   MD5 esperado:   6F15EB27D6724DC424ABB66264EF7468
2. Abra o DeltaPatcher (ou xdelta UI), escolha a ROM original como
   "Original file", o arquivo 999_teste2_ptbr.xdelta como patch e
   aplique. Guarde a ROM original intacta (backup) e jogue a cópia
   nova no melonDS.

ROTEIRO DE TESTE (mande prints do que estranhar)
1. Tela de título: crédito "Traduções: TheNobre" na tela de baixo e
   botões Iniciar / Continuar / Apagar dados / Memórias da fuga.
2. Toque em Iniciar e leia a abertura: acentos, quebras de linha e o
   marcador de avanço no fim das falas.
3. Na primeira sala: botões da tela de baixo (calc., arq., mapa,
   menu, salvar), examine objetos e abra o inventário (Combinar /
   Buscar / Voltar).
4. Abra o mapa (Convés A/B/C/E) e a calculadora (RAIZ DIGITAL /
   LIMPAR).
5. Salve o jogo e volte ao título: tela de save em português.
"""


def main():
    if STAGE.exists():
        shutil.rmtree(STAGE)
    n = 0
    for src in (ROOT / "build" / "reinseridos", ROOT / "build" / "texturas"):
        for f in src.rglob("*"):
            if f.is_file():
                dest = STAGE / f.relative_to(src)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, dest)
                n += 1
    for nome in ("kanji_n.dat", "kanji_b.dat", "kanji_i.dat", "kanji_s.dat"):
        dest = STAGE / "etc" / nome
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "build" / "fontes" / nome, dest)
        n += 1
    arm9 = ROOT / "build" / "arm9_ptbr.bin"
    if arm9.exists():
        dest = STAGE / "_sistema" / "arm9.bin"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(arm9, dest)
        n += 1
    print(f"{n} arquivos alterados em {STAGE}")

    subprocess.run([sys.executable, str(ROOT / "scripts" / "03_reempacotar.py"),
                    str(ORIG), str(STAGE), str(ROM)], check=True)

    subprocess.run(["xdelta3", "-f", "-e", "-s", str(ORIG), str(ROM),
                    str(PATCH)], check=True)
    check = ROOT / "build" / "999_teste2_conferencia.nds"
    subprocess.run(["xdelta3", "-f", "-d", "-s", str(ORIG), str(PATCH),
                    str(check)], check=True)
    h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert h(check) == h(ROM), "patch não reproduz a ROM de teste"
    check.unlink()
    print(f"patch validado em cópia limpa: {PATCH} ({PATCH.stat().st_size:,} bytes)")

    ZIP.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(PATCH, PATCH.name)
        z.writestr("LEIA-ME-TESTE2.txt", LEIA_ME)
    print(f"zip: {ZIP} ({ZIP.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
