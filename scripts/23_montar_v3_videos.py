#!/usr/bin/env python3
"""Monta a v3 da tradução PT-BR de 999 (DS): vídeos legendados.

Novidade da v3 (pedido do Thiago): os 5 vídeos com texto queimado
nos frames ganham legenda PT-BR fixa na base inferior, no padrão
dele (igual ao Avalon Code): amarelo queimado forte (#FFBE00),
contorno preto, fonte grande e definida (Liberation Sans Bold
18px, centrada, baseline a 14px da borda inferior), SEM tarja ou
caixa escura atrás. O texto em inglês foi apagado/limpo onde
viável; resíduos declarados no RELATORIO.txt.

Vídeos (scripts 20-22, re-codificados Mobiclip -mobiclip 2
-moflex 0, tabelas DS, qp 18, mesmos fps/frames/dimensões):
- movie/opening_demo_010.mods (abertura)
- movie/prea_010.mods, movie/preb_010.mods (prévias)
- movie/seekawayout_010.mods, movie/youfoundit_010.mods

Passos:
1. Estágio = build/final_arquivos (v1) + os 5 vídeos de
   build/videos_v3/; reempacota sobre a ROM original exata
   (03_reempacotar.py) e reaplica o banner da v2
   (19_montar_v2_banner.py).
2. Prova: comparação arquivo a arquivo v2 x v3 — só os 5 vídeos
   podem diferir; banner/arm9/arm7 idênticos.
3. Patch 999_ptbr_v3.xdelta contra a ROM original exata
   (CRC32 D7F85F15); valida em cópia limpa byte a byte e confere
   que recusa a ROM já traduzida (v2) como base.
4. Zip ~/workspace/your_files/999_ptbr_v3.zip no formato das
   anteriores: patch, LEIA-ME/RELATORIO atualizados (a partir dos
   da v2), scripts/*.py (00-23) e tabelas TSV. Sem ROM/extraídos/
   texturas/vídeos originais.
"""
import hashlib
import importlib.util
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "original" / "999_usa.nds"
V2 = ROOT / "build" / "999_ptbr_v2.nds"
V3 = ROOT / "build" / "999_ptbr_v3.nds"
PATCH = ROOT / "build" / "999_ptbr_v3.xdelta"
STAGE = ROOT / "build" / "v3_arquivos"
ZIP_V2 = ROOT.parent / "your_files" / "999_ptbr_v2.zip"
ZIP = ROOT.parent / "your_files" / "999_ptbr_v3.zip"
PY = ROOT / ".venv" / "bin" / "python"
if not PY.exists():
    PY = Path(sys.executable)

VIDEOS = ["opening_demo_010.mods", "prea_010.mods", "preb_010.mods",
          "seekawayout_010.mods", "youfoundit_010.mods"]


def carregar_banner():
    spec = importlib.util.spec_from_file_location(
        "banner_v2", ROOT / "scripts" / "19_montar_v2_banner.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def xdelta(args):
    return subprocess.run(["xdelta3", *args], capture_output=True, text=True)


def main() -> int:
    # 1. Estágio v1 + 5 vídeos legendados, reempacota, reaplica banner.
    if STAGE.exists():
        shutil.rmtree(STAGE)
    shutil.copytree(ROOT / "build" / "final_arquivos", STAGE)
    for nome in VIDEOS:
        dest = STAGE / "movie" / nome
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "build" / "videos_v3" / nome, dest)
    sem_banner = ROOT / "build" / "_v3_sem_banner.nds"
    subprocess.run([str(PY), str(ROOT / "scripts" / "03_reempacotar.py"),
                    str(ORIG), str(STAGE), str(sem_banner)], check=True)
    banner = carregar_banner()
    v3 = banner.editar_banner(sem_banner.read_bytes())
    banner.conferir(v3, "v3")
    sem_banner.unlink()
    V3.write_bytes(v3)
    print(f"build v3: {V3} ({len(v3):,} bytes)")

    # 2. Prova: só os 5 vídeos diferem da v2.
    sys.path.insert(0, str(ROOT / ".venv" / "lib"))
    import ndspy.rom
    r2 = ndspy.rom.NintendoDSRom.fromFile(str(V2))
    r3 = ndspy.rom.NintendoDSRom.fromFile(str(V3))
    assert len(r2.files) == len(r3.files)
    diferem = []
    for i in range(len(r2.files)):
        if r2.files[i] != r3.files[i]:
            nome = r2.filenames.filenameOf(i) or f"_sem_nome/{i:04d}.bin"
            diferem.append(nome)
            assert r3.files[i] == (ROOT / "build" / "videos_v3" /
                                   Path(nome).name).read_bytes(), nome
    esperado = sorted(f"movie/{n}" for n in VIDEOS)
    assert sorted(diferem) == esperado, diferem
    assert r2.iconBanner == r3.iconBanner, "banner difere da v2"
    assert r2.arm9 == r3.arm9 and r2.arm7 == r3.arm7
    print(f"v2 x v3: só os 5 vídeos diferem {esperado}; "
          "banner/arm9/arm7 idênticos")

    # 3. Patch contra a original exata + validações.
    r = xdelta(["-f", "-e", "-s", str(ORIG), str(V3), str(PATCH)])
    assert r.returncode == 0, r.stderr
    aplicado = ROOT / "build" / "_v3_aplicado.nds"
    r = xdelta(["-f", "-d", "-s", str(ORIG), str(PATCH), str(aplicado)])
    assert r.returncode == 0, r.stderr
    assert aplicado.read_bytes() == v3, "patch não reproduz o build v3"
    aplicado.unlink()
    print(f"patch {PATCH.name}: {PATCH.stat().st_size:,} bytes; "
          "aplicado em cópia limpa reproduz a v3 byte a byte")
    r = xdelta(["-f", "-d", "-s", str(V2), str(PATCH),
                str(ROOT / "build" / "_v3_errado.nds")])
    (ROOT / "build" / "_v3_errado.nds").unlink(missing_ok=True)
    assert r.returncode != 0, "patch aceitou a ROM v2 como base!"
    print("patch recusa a ROM já traduzida (base tem de ser a original)")

    # 4. LEIA-ME/RELATORIO da v3 a partir dos da v2.
    with zipfile.ZipFile(ZIP_V2) as z:
        leia = z.read("LEIA-ME.txt").decode("utf-8")
        rel = z.read("RELATORIO.txt").decode("utf-8")
        tabelas = {n: z.read(n) for n in z.namelist()
                   if n.startswith("tabelas/")}
    leia = (leia
            .replace("versão 2", "versão 3")
            .replace("999_ptbr_v2.xdelta", "999_ptbr_v3.xdelta")
            .replace("999_ptbr_v2.nds", "999_ptbr_v3.nds")
            .replace("correções futuras (v3...)",
                     "correções futuras (v4...)")
            .replace("(nem sobre a v1: o patch da v2 recusa outra base).",
                     "(nem sobre a v1/v2: o patch da v3 recusa outra base).")
            .replace("- O que ficou em inglês de propósito (senhas e códigos de puzzle\n"
                     "  cuja lógica usa as letras, e o texto gravado no vídeo de\n"
                     "  abertura) está listado no RELATORIO.txt.",
                     "- Os vídeos com texto (abertura, prévias e as telas\n"
                     "  \"PROCURE UMA SAÍDA!\"/\"VOCÊ ACHOU\") estão legendados em\n"
                     "  português na base da tela, em amarelo com contorno\n"
                     "  preto e sem tarja atrás. O que ficou em inglês de\n"
                     "  propósito (senhas e códigos de puzzle cuja lógica usa\n"
                     "  as letras) está listado no RELATORIO.txt."))
    rel = (rel
           .replace("PT-BR v2", "PT-BR v3")
           .replace("999_ptbr_v2.xdelta", "999_ptbr_v3.xdelta")
           .replace('2. "Why do I..." na abertura: o texto está gravado nos frames do\n'
                    "   vídeo de abertura (formato de vídeo do jogo), sem\n"
                    "   reencodificação viável com segurança. É o único texto de\n"
                    "   história em inglês restante.",
                    "2. Vídeos: os 5 vídeos com texto queimado foram legendados\n"
                    "   na v3 (ver NOVIDADE DA V3). Resíduos declarados: na\n"
                    "   abertura, o texto vertical semitransparente \"Is this\n"
                    "   about God...?\" continua vagamente legível atrás da arte\n"
                    "   (apagar destruiria o fundo); áreas de fundo borradas\n"
                    "   onde o texto em inglês foi limpo (rosto do Junpei,\n"
                    "   gelo, jornal, personagens); nomes-fantasma JUNPEI/AKANE,\n"
                    "   fórmula química da glicerina e \"Nonary Game\" mantidos.\n"
                    "   Nas prévias: jornal diegético \"MISSING!...\" e placa\n"
                    "   \"3rd class\" visíveis ao fundo, borrões de limpeza nas\n"
                    "   bordas, e \"Titanic\"/\"【Gordain】\" mantidos por serem\n"
                    "   idênticos em português.")
           .replace("VALIDAÇÃO FEITA",
                    "NOVIDADE DA V3\n"
                    "- Vídeos legendados: os 5 vídeos com texto queimado nos\n"
                    "  frames (abertura, prévias A/B, \"PROCURE UMA SAÍDA!\" e\n"
                    "  \"VOCÊ ACHOU\") ganharam legenda PT-BR fixa na base\n"
                    "  inferior da tela, no padrão do Thiago (igual ao Avalon\n"
                    "  Code): amarelo queimado forte (#FFBE00), contorno preto,\n"
                    "  fonte grande e definida (Liberation Sans Bold 18px,\n"
                    "  centrada, afastada da borda inferior), SEM tarja/caixa\n"
                    "  escura atrás. O texto em inglês foi apagado/limpo onde\n"
                    "  viável; o timing de cada legenda acompanha o bloco\n"
                    "  original. Painel RED da abertura redesenhado: VACANT\n"
                    "  virou LIVRE, como nas texturas. Re-codificação Mobiclip\n"
                    "  com tabelas do DS (-mobiclip 2 -moflex 0, qp 18), mesmos\n"
                    "  fps/frames/dimensões dos originais (scripts 20-22).\n"
                    "- Inclui tudo da v2 (banner personalizado) e da v1: em\n"
                    "  relação ao build v2, só os 5 arquivos de vídeo mudaram\n"
                    "  (comparação arquivo a arquivo no\n"
                    "  scripts/23_montar_v3_videos.py).\n\n"
                    "VALIDAÇÃO FEITA"))
    assert "versão 3" in leia and "NOVIDADE DA V3" in rel

    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(PATCH, "999_ptbr_v3.xdelta")
        z.writestr("LEIA-ME.txt", leia)
        z.writestr("RELATORIO.txt", rel)
        for s in sorted((ROOT / "scripts").glob("*.py")):
            z.write(s, f"scripts/{s.name}")
        for nome, dados in sorted(tabelas.items()):
            z.writestr(nome, dados)
    with zipfile.ZipFile(ZIP) as z:
        nomes = z.namelist()
        assert not any(n.endswith((".nds", ".rar", ".mods"))
                       for n in nomes), nomes
    print(f"zip {ZIP}: {ZIP.stat().st_size:,} bytes, {len(nomes)} arquivos")
    print("sha256 v3:", hashlib.sha256(v3).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
