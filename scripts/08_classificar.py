#!/usr/bin/env python3
"""Classifica strings de traducao/textos.tsv em visiveis x internas.

Uso: python3 scripts/08_classificar.py
Gera traducao/classificacao.tsv (local, nunca GitHub) e imprime contagens
de ocorrencias e unicas por classe/arquivo. Criterios em docs/MAPEAMENTO.md.
"""
import csv
import re
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ENTRADA = BASE / "traducao" / "textos.tsv"
SAIDA = BASE / "traducao" / "classificacao.tsv"

ARQUIVOS_INTERNOS = {
    "etc/bg.dat", "etc/camera.dat", "etc/debug.dat", "etc/debug_c.dat",
    "etc/frame.dat", "etc/minigame.dat", "etc/movie.dat", "etc/novel.dat",
    "etc/pose.dat", "etc/sound.dat", "etc/system_obj.dat",
    "etc/system_obj_v.dat",
}
PREFIXOS_INTERNOS = ("etc/kanji_", "scr/debug", "scr/test")
RE_ID = re.compile(r"^[$:?~@&]")
RE_ARQUIVO = re.compile(r"\.(fsb|dat)$", re.I)
RE_CAIXA_ID = re.compile(r"^[A-Z][A-Z0-9_]*\d*$")
RE_LETRA = re.compile(r"[A-Za-z]")
RE_RUIDO = re.compile(r"[ｦ-ﾟ\x00-\x1f]")


def classificar(arquivo, s):
    if arquivo in ARQUIVOS_INTERNOS or arquivo.startswith(PREFIXOS_INTERNOS):
        return "interna", "arquivo interno/debug/recurso"
    if RE_RUIDO.search(s):
        return "interna", "ruido/bytecode"
    if RE_ID.match(s):
        return "interna", "id/rotulo"
    if RE_ARQUIVO.search(s):
        return "interna", "nome de arquivo"
    if not RE_LETRA.search(s):
        return "interna", "japones interno"
    if arquivo.startswith("scr/"):
        if s.endswith("▼"):
            return "visivel", "fala/narracao/exame"
        if " " in s:
            return "visivel", "escolha/frase sem marcador"
        return "interna", "funcao/token do script"
    if arquivo == "etc/sysmes.dat":
        if RE_CAIXA_ID.match(s) and " " not in s:
            return "interna", "id de mensagem"
        return "visivel", "mensagem de sistema/save"
    if arquivo == "etc/file.dat":
        return "visivel", "arquivo/dica do jogo"
    if arquivo == "etc/item.dat":
        return "visivel", "nome de item"
    if arquivo == "etc/staff.dat":
        if re.fullmatch(r"[A-Z]Ending", s):
            return "interna", "marcador de final dos creditos"
        return "visivel", "creditos"
    if arquivo == "etc/room.dat":
        if s.endswith("ROOT"):
            return "interna", "marcador de rota"
        return "visivel", "nome de sala"
    if arquivo == "etc/chara.dat":
        return "visivel", "nome de personagem"
    return "interna", "sem regra de visibilidade"


def main():
    linhas = list(csv.DictReader(ENTRADA.open(encoding="utf-8"), delimiter="\t"))
    with SAIDA.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["arquivo", "offset", "original", "classe", "motivo"])
        for r in linhas:
            r["classe"], r["motivo"] = classificar(r["arquivo"], r["original"])
            w.writerow([r["arquivo"], r["offset"], r["original"],
                        r["classe"], r["motivo"]])
    for classe in ("visivel", "interna"):
        sel = [r for r in linhas if r["classe"] == classe]
        print(f"{classe}: {len(sel)} ocorrencias, "
              f"{len(set(r['original'] for r in sel))} unicas")
    print(f"total: {len(linhas)} ocorrencias, "
          f"{len(set(r['original'] for r in linhas))} unicas")
    print("\nvisiveis por arquivo (ocorrencias/unicas):")
    por = {}
    for r in linhas:
        if r["classe"] == "visivel":
            por.setdefault(r["arquivo"], []).append(r["original"])
    for arquivo in sorted(por):
        vals = por[arquivo]
        print(f"  {arquivo}: {len(vals)}/{len(set(vals))}")
    print("\nmotivos (ocorrencias):")
    for motivo, n in Counter(r["motivo"] for r in linhas).most_common():
        print(f"  {n:6d}  {motivo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
