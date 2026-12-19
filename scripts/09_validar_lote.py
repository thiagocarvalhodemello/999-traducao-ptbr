#!/usr/bin/env python3
"""Valida e funde os grupos de um lote no dicionario de traducao.

Uso: python3 scripts/09_validar_lote.py traducao/lote1/grupo*.tsv
- Confere cada original contra traducao/classificacao.tsv (visivel).
- Paridade de TODOS os codigos de controle (⑲ quebra, ⑳f0./f1./f2.
  enfase, ⑳wNN. espera, ⑳B? botao, ⑳KNN. icone, ⑳C0-C5/⑳S0. estilo,
  ⑳n/⑳N, ⑳Z, ▼, 【】, 《》, Ｄ, Ｓ, │), sem Ｓ residual na traducao,
  charset permitido, codificacao
  PT-BR->jogo sem perda (via 05_reinserir.codificar_texto/decodificar).
- Detecta conflitos (mesmo original, traducoes diferentes entre grupos).
- Funde em traducao/dicionario.tsv (original/traducao, local) preservando
  entradas anteriores; conflito com o dicionario existente e erro.
- Estima largura: soma dos avancos da kanji_n (build/fontes) por string;
  sinaliza paginas (trechos entre ▼) acima de ~4 linhas de 240px.
"""
import csv
import glob
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "scripts"))
from importlib import import_module
reinserir = import_module("05_reinserir")

PERMITIDOS_EXTRA = set("áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ▼【】Ｄ→・《》　♪―■⑲⑳│")  # 《》/U+3000/♪/―: símbolos do original com glifo nas fontes n/b/i; ■: glifo só na kanji_s (tela de arquivos/dicas, uso do original)


def charset_ok(s):
    return all(ord(c) < 128 or c in PERMITIDOS_EXTRA for c in s)


def larguras():
    """avanco por caractere na kanji_n acentuada (build/fontes)."""
    fonte = import_module("06_fonte")
    glifos, _ = fonte.parse_fonte((BASE / "build/fontes/kanji_n.dat").read_bytes())
    por_codigo = {g.codigo: g.avanco for g in glifos}
    def avanco(ch):
        if ch in "⑲⑳│":
            return 0
        if ch in reinserir.MAPA_ACENTOS:
            return por_codigo.get(reinserir.MAPA_ACENTOS[ch], 6)
        raw = ch.encode("shift_jis")
        codigo = raw[0] if len(raw) == 1 else int.from_bytes(raw, "big")
        return por_codigo.get(codigo, 6)
    return avanco


def estimar_caixas(dicionario):
    """Paginas (trechos entre ▼) que passariam de ~4 linhas de 240px."""
    avanco = larguras()
    longas = []
    for o, t in dicionario.items():
        for pagina in t.split("▼"):
            pagina = reinserir.RE_CODIGOS.sub("", pagina)
            px = sum(avanco(c) for c in pagina)
            if px > 4 * 240:
                longas.append((px, t))
    return sorted(longas, reverse=True)


def main():
    arquivos = []
    for padrao in sys.argv[1:]:
        arquivos += sorted(glob.glob(padrao))
    if not arquivos:
        print(__doc__)
        return 2
    visiveis = set()
    for r in csv.DictReader((BASE / "traducao/classificacao.tsv").open(encoding="utf-8"), delimiter="\t"):
        if r["classe"] == "visivel":
            visiveis.add(r["original"])
    dic_path = BASE / "traducao/dicionario.tsv"
    dicionario = {}
    if dic_path.exists():
        for r in csv.DictReader(dic_path.open(encoding="utf-8"), delimiter="\t"):
            dicionario[r["original"]] = r["traducao"]
    erros, novos, conflitos = [], 0, []
    for arq in arquivos:
        linhas = list(csv.DictReader(Path(arq).open(encoding="utf-8"), delimiter="\t"))
        vistos = set()
        for r in linhas:
            o, t = r["original"], r["traducao"]
            if o in vistos:
                erros.append(f"{arq}: duplicado {o[:60]!r}")
            vistos.add(o)
            if o not in visiveis:
                erros.append(f"{arq}: original nao visivel/desconhecido {o[:60]!r}")
            if not t.strip():
                erros.append(f"{arq}: traducao vazia {o[:60]!r}")
                continue
            if reinserir.codigos_controle(o) != reinserir.codigos_controle(t):
                erros.append(f"{arq}: paridade de codigos "
                             f"{reinserir.codigos_controle(o)} != "
                             f"{reinserir.codigos_controle(t)} em {o[:60]!r}")
            if "Ｓ" in t:
                erros.append(f"{arq}: Ｓ residual {t[:60]!r}")
            if not charset_ok(t):
                maus = sorted({c for c in t if not (ord(c) < 128 or c in PERMITIDOS_EXTRA)})
                erros.append(f"{arq}: charset {maus} em {t[:60]!r}")
            try:
                volta = reinserir.decodificar_texto(reinserir.codificar_texto(t))
                if volta != t:
                    erros.append(f"{arq}: codificacao com perda {t[:60]!r} -> {volta[:60]!r}")
            except Exception as e:
                erros.append(f"{arq}: codificacao falhou {t[:60]!r}: {e}")
            if o in dicionario and dicionario[o] != t:
                conflitos.append((o, dicionario[o], t))
            elif o not in dicionario:
                dicionario[o] = t
                novos += 1
        print(f"{arq}: {len(linhas)} linhas")
    for o, antiga, nova in conflitos:
        print(f"CONFLITO {o[:70]!r}\n  dicionario: {antiga[:90]!r}\n  grupo:      {nova[:90]!r}")
    if erros:
        print(f"\n{len(erros)} ERROS:")
        for e in erros[:60]:
            print(" ", e)
        return 1
    if conflitos:
        print(f"\n{len(conflitos)} conflitos: dicionario NAO atualizado")
        return 1
    with dic_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["original", "traducao"])
        for o in sorted(dicionario):
            w.writerow([o, dicionario[o]])
    total_vis = len(visiveis)
    print(f"\nOK: {novos} novas entradas; dicionario com {len(dicionario)} "
          f"de {total_vis} unicas visiveis ({100*len(dicionario)/total_vis:.1f}%)")
    longas = estimar_caixas(dicionario)
    print(f"paginas acima de ~4 linhas (960px): {len(longas)}")
    for px, t in longas[:10]:
        print(f"  {px}px  {t[:90]!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
