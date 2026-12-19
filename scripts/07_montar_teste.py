#!/usr/bin/env python3
"""Monta os arquivos alterados do patch de teste (antes da tradução em massa).

Lê traducao/teste.tsv — tabela SEPARADA da principal (textos.tsv), só com o
conjunto pequeno e visível do início do jogo (mensagens de save de
etc/sysmes.dat, abertura narrativa de scr/a01b.fsb e tutorial/exames da
primeira sala em scr/a01.fsb), com todos os acentos PT-BR. A tabela
principal não é tocada, para o teste não poluir a tradução em massa.

Reinsere via 05_reinserir.py (modo append, com validação estrutural),
junta as 4 fontes acentuadas de build/fontes/ e grava tudo em
build/teste_arquivos/, pronto para o 03_reempacotar.py:

  .venv/bin/python scripts/07_montar_teste.py
  .venv/bin/python scripts/03_reempacotar.py original/999_usa.nds \\
      build/teste_arquivos build/999_teste.nds
"""
import csv
import importlib.util
import os
import shutil
import sys
from collections import defaultdict

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
spec = importlib.util.spec_from_file_location(
    "reinserir", os.path.join(BASE, "scripts", "05_reinserir.py"))
reinserir_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reinserir_mod)


def main() -> int:
    por_arquivo = defaultdict(dict)
    lista = []
    with open(os.path.join(BASE, "traducao", "teste.tsv"), encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["traducao"].strip():
                por_arquivo[r["arquivo"]][int(r["offset"])] = \
                    reinserir_mod.codificar_texto(r["traducao"])
                lista.append((r["arquivo"], r["traducao"]))
    if not por_arquivo:
        print("traducao/teste.tsv sem traduções preenchidas")
        return 1

    saida_base = os.path.join(BASE, "build", "teste_arquivos")
    if os.path.isdir(saida_base):
        shutil.rmtree(saida_base)
    for rel, subs in sorted(por_arquivo.items()):
        d = open(os.path.join(BASE, "extraido", rel), "rb").read()
        novo = reinserir_mod.reinserir(d, subs, "append")
        reinserir_mod.validar(d, novo, subs, "append")
        destino = os.path.join(saida_base, rel)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        open(destino, "wb").write(novo)
        print(f"{rel}: {len(subs)} ocorrências reinseridas "
              f"({len(d)} -> {len(novo)} bytes)")

    for nome in ("kanji_n.dat", "kanji_b.dat", "kanji_i.dat", "kanji_s.dat"):
        destino = os.path.join(saida_base, "etc", nome)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        shutil.copyfile(os.path.join(BASE, "build", "fontes", nome), destino)
        print(f"etc/{nome}: fonte acentuada copiada de build/fontes/")

    print(f"\nTotal: {len(lista)} ocorrências, "
          f"{len({t for _, t in lista})} strings únicas traduzidas no teste.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
