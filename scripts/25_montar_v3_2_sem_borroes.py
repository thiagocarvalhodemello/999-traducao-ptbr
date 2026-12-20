#!/usr/bin/env python3
"""Monta a v3.2 da tradução PT-BR de 999 (DS): vídeos sem borrões.

Pedido do Thiago após testar a v3.1: refazer a edição dos 5 vídeos
DEIXANDO as palavras em inglês de fundo, com as legendas PT-BR por
cima, para ficar menos feio que os borrões de limpeza (inpainting)
sobre as palavras originais da v3/v3.1.

Método: parte dos frames ORIGINAIS intactos — sem apagar, sem
inpainting, sem máscara, sem borrão nenhum sobre o texto EN ou a
arte — e queima só a legenda PT-BR no padrão dele (fixa na base
inferior com leve afastamento da borda, amarelo queimado #FFBE00 +
contorno preto, Liberation Sans Bold 18px centrada, baseline a 14px
da borda, sem tarja escura). Mesmos blocos, textos e timing da
v3/v3.1: reaproveita os scripts 20-22 trocando a limpeza por
identidade (clean/clean_frame viram no-op) e redefinindo os blocos
que apagavam/redesenhavam por cima do original:
  - abertura blk_intro: não zera mais o fundo preto (o "Why do I..."
    original fica visível atrás da legenda);
  - abertura blk_seek: painel RED fica com o "VACANT" original (o
    redesenho "LIVRE" da v3 exigia limpar o painel); a legenda
    "Procure uma saída..." cobre o sentido;
  - abertura blk_now: sem blur/escurecimento artificial no fim;
  - curtos: seek mantém partículas e o "SEEK A WAY OUT!" originais
    o tempo todo; youfound mantém o "YOU FOUND IT" e a estática.
Áudio: mesmo remux provado na v3.1 (script 24): vídeo legendado em
copy + áudio original embutido (vx_audio) decodificado e
re-codificado pelo muxer mobipeg com -mo_audio codebook; header de
áudio igual ao original, mesmo nº de amostras, correlação alta.
Vídeo: mobipeg -mobiclip 2 -moflex 0 (tabelas DS), qp 18, mesmos
frames/fps/dimensões, re-decode conferido.

Depois: estágio v1 + 5 vídeos + banner da v2, prova arquivo a
arquivo de que só os 5 movie/*.mods diferem da v3.1, patch contra a
ROM original exata e zip v3.2 no formato anterior. Sem push.

Uso (raiz do projeto, venv com numpy/Pillow/opencv):
  ~/workspace/avalon-code-revisao/.venv/bin/python \
      scripts/25_montar_v3_2_sem_borroes.py
"""
import hashlib
import importlib.util
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "original" / "999_usa.nds"
V31 = ROOT / "build" / "999_ptbr_v3.1.nds"
V32 = ROOT / "build" / "999_ptbr_v3.2.nds"
PATCH = ROOT / "build" / "999_ptbr_v3.2.xdelta"
STAGE = ROOT / "build" / "v3_2_arquivos"
VID_MUDO = ROOT / "build" / "videos_v3_2_mudos"
VID_OUT = ROOT / "build" / "videos_v3_2"
ZIP_V31 = ROOT.parent / "your_files" / "999_ptbr_v3.1.zip"
ZIP = ROOT.parent / "your_files" / "999_ptbr_v3.2.zip"
PY = ROOT / ".venv" / "bin" / "python"
if not PY.exists():
    PY = Path(sys.executable)
MOBIPEG = Path(os.environ.get(
    "MOBIPEG_FFMPEG",
    os.path.expanduser(
        "~/workspace/avalon-code-revisao/tools_local/mobipeg/ffmpeg")))
FFPROBE = MOBIPEG.with_name("ffprobe")
QP = 18

VIDEOS = ["opening_demo_010.mods", "prea_010.mods", "preb_010.mods",
          "seekawayout_010.mods", "youfoundit_010.mods"]


def carregar(nome_arquivo, nome_modulo):
    spec = importlib.util.spec_from_file_location(
        nome_modulo, ROOT / "scripts" / nome_arquivo)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ vídeos
def videos_sem_borroes():
    """Gera os 5 vídeos legendados (mudos) sobre os frames originais."""
    VID_MUDO.mkdir(parents=True, exist_ok=True)
    VID_OUT.mkdir(parents=True, exist_ok=True)
    resultados = {}

    # --- curtos (script 20): original intacto + legenda com mesmo alpha
    curtos = carregar("20_videos_curtos.py", "videos_curtos")
    alphas = {
        "seekawayout_010": [(51, 0.0), (52, 0.35), (55, 1.0), (105, 1.0),
                            (106, 0.8), (107, 0.55), (108, 0.3),
                            (109, 0.1), (110, 0.0)],
        "youfoundit_010": [(0, 0.0), (1, 0.36), (4, 0.59), (10, 0.73),
                           (14, 1.0),
                           (96, 1.0), (104, 0.95), (108, 0.8),
                           (112, 0.55), (116, 0.2), (119, 0.0)],
    }
    pares_curtos = {}
    for nome, cfg in curtos.VIDEOS.items():
        src = ROOT / "extraido" / "movie" / (nome + ".mods")
        dst = VID_MUDO / (nome + ".mods")
        orig = curtos.decode(str(src))
        mask = curtos.text_mask(cfg["text"])
        new = orig.copy()                      # fundo original intacto
        for f in range(len(orig)):
            a = curtos.interp_alpha(f, alphas[nome])
            if a > 0:
                new[f] = curtos.draw_subtitle(orig[f], mask, a)
        curtos.encode(new, str(dst), cfg["fps"], QP)
        back = curtos.decode(str(dst))
        assert back.shape == orig.shape, (nome, back.shape, orig.shape)
        print(f"{nome}: {len(orig)} frames, fundo original intacto + "
              f"legenda {cfg['text']!r}; {src.stat().st_size:,} -> "
              f"{dst.stat().st_size:,} bytes (mudo, qp={QP})")
        pares_curtos[nome] = (orig, back)
        resultados[nome + ".mods"] = (orig, back)
    curtos.proof_sheet(pares_curtos,
                       str(VID_OUT / "folha_seek_youfound.png"))

    # --- abertura (script 21): clean vira identidade; blocos que
    # apagavam/redesenhavam são redefinidos sem tocar no fundo.
    ab = carregar("21_video_abertura.py", "video_abertura")
    ab.clean = lambda fr, *a, **k: fr          # sem inpainting nenhum

    def blk_intro(fr, i):
        # fundo preto original COM o texto EN; só a legenda por cima
        if 14 <= i <= 64:
            return ab.subtitle(fr, ["Por que eu..."],
                               ab.inout(i, 14, 24, 54, 64))
        if 65 <= i <= 119:
            return ab.subtitle(fr, ["sei?"],
                               ab.inout(i, 66, 76, 108, 118))
        if 120 <= i <= 150:
            return ab.subtitle(fr, ["Por que..."], ab.ramp(i, 120, 129))
        if 151 <= i <= 203:
            return ab.subtitle(fr, ["Por que...", "Por que eu sei..."],
                               ab.inout(i, 151, 158, 190, 202))
        if 210 <= i <= 261:
            return ab.subtitle(fr, ["dessas coisas?"],
                               ab.inout(i, 212, 235, 256, 262))
        return fr

    def blk_seek(fr, i):
        # painel RED mantém o "VACANT" original (sem redesenho/borrão)
        return ab.subtitle(fr, ["Procure uma saída..."],
                           ab.inout(i, 690, 698, 758, 768))

    def blk_now(fr, i):
        lines = ["Agora, chegou a hora.", "Que o nosso jogo comece."]
        if i <= 1052:
            a = ab.ramp(i, 972, 983)
            if i < 1002:
                return ab.subtitle(fr, lines[:1], a)
            if i < 1012:
                layer = Image.new("RGBA", (ab.W * ab.SS, ab.H * ab.SS),
                                  (0, 0, 0, 0))
                d = ImageDraw.Draw(layer)
                ab._draw_line(d, lines[0], ab.W / 2,
                              ab.BASELINE - ab.LINE_H, ab.FONT_SIZE, a)
                ab._draw_line(d, lines[1], ab.W / 2, ab.BASELINE,
                              ab.FONT_SIZE, ab.ramp(i, 1002, 1012))
                base = Image.fromarray(fr).convert("RGBA")
                base.alpha_composite(
                    layer.resize((ab.W, ab.H), Image.LANCZOS))
                return np.asarray(base.convert("RGB"))
            return ab.subtitle(fr, lines, a)
        # saída: só a legenda desvanece; fundo original sem blur nosso
        return ab.subtitle(fr, lines, 1.0 - ab.ramp(i, 1053, 1072))

    ab.BLOCKS = [(a, b, {"blk_intro": blk_intro, "blk_seek": blk_seek,
                         "blk_now": blk_now}.get(fn.__name__, fn))
                 for a, b, fn in ab.BLOCKS]
    src = ROOT / "extraido" / "movie" / "opening_demo_010.mods"
    dst = VID_MUDO / "opening_demo_010.mods"
    frames = ab.decode(str(src))
    out = ab.process(frames)
    ab.encode(out, str(dst), QP)
    back = ab.decode(str(dst))
    assert back.shape == frames.shape, (back.shape, frames.shape)
    print(f"opening_demo_010: {len(frames)} frames, fundo original "
          f"intacto + legendas; {src.stat().st_size:,} -> "
          f"{dst.stat().st_size:,} bytes (mudo, qp={QP})")
    ab.proof_sheet(frames, back, str(VID_OUT / "folha_abertura.png"))
    resultados["opening_demo_010.mods"] = (frames, back)

    # --- prévias (script 22): clean_frame vira identidade
    prev = carregar("22_videos_previas.py", "videos_previas")
    prev.clean_frame = lambda frame, name, i: frame.copy()
    proof_rows = []
    for nome in ("prea_010", "preb_010"):
        src = ROOT / "extraido" / "movie" / (nome + ".mods")
        dst = VID_MUDO / (nome + ".mods")
        frames = prev.decode(str(src))
        out = prev.process(nome, frames)
        prev.encode(out, str(dst), QP)
        back = prev.decode(str(dst))
        assert back.shape == frames.shape, (nome, back.shape, frames.shape)
        print(f"{nome}: {len(frames)} frames, fundo original intacto + "
              f"legendas; {src.stat().st_size:,} -> "
              f"{dst.stat().st_size:,} bytes (mudo, qp={QP})")
        for idx, label in prev.PROOF[nome]:
            proof_rows.append((f"{nome} f{idx} {label} antes", frames[idx]))
            proof_rows.append((f"{nome} f{idx} {label} depois", back[idx]))
        resultados[nome + ".mods"] = (frames, back)
    cols = 4
    rows = (len(proof_rows) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * prev.W, rows * (prev.H + 14)),
                      (25, 25, 25))
    d = ImageDraw.Draw(sheet)
    for k, (label, im) in enumerate(proof_rows):
        x, y = (k % cols) * prev.W, (k // cols) * (prev.H + 14)
        sheet.paste(Image.fromarray(im), (x, y + 14))
        d.text((x + 3, y + 3), label, fill=(255, 255, 0))
    sheet.save(VID_OUT / "folha_previas.png")
    print(f"folha de prova: {VID_OUT / 'folha_previas.png'} {sheet.size}")
    return resultados


# ------------------------------------------------------------------- áudio
def header(p: Path) -> dict:
    d = p.read_bytes()[:0x30]
    assert d[:6] == b"MODSN3", p
    frames, w, h = struct.unpack_from("<III", d, 8)
    return {"frames": frames, "w": w, "h": h, "fps": d[23],
            "audio_flag": struct.unpack_from("<H", d, 0x18)[0],
            "canais": struct.unpack_from("<H", d, 0x1A)[0],
            "taxa": struct.unpack_from("<I", d, 0x1C)[0]}


def probe_audio(p: Path) -> str:
    return subprocess.run(
        [str(FFPROBE), "-hide_banner", "-loglevel", "error",
         "-select_streams", "a:0", "-show_entries",
         "stream=codec_name,sample_rate,channels", "-of", "csv=p=0",
         str(p)], capture_output=True, text=True,
        check=True).stdout.strip()


def decode_audio(p: Path):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as t:
        tmp = t.name
    try:
        subprocess.run([str(MOBIPEG), "-hide_banner", "-loglevel", "error",
                        "-y", "-i", str(p), "-map", "0:a",
                        "-c:a", "pcm_s16le", tmp], check=True)
        with wave.open(tmp) as w:
            n, ch, rate = w.getnframes(), w.getnchannels(), w.getframerate()
            data = struct.unpack(f"<{n * ch}h", w.readframes(n))
        return rate, ch, data
    finally:
        os.unlink(tmp)


def remux_audio(nome: str) -> None:
    """Igual à v3.1: vídeo legendado em copy + áudio original vx_audio."""
    orig = ROOT / "extraido" / "movie" / nome
    leg = VID_MUDO / nome
    out = VID_OUT / nome
    ho, hl = header(orig), header(leg)
    assert ho["audio_flag"] == 1 and hl["audio_flag"] == 0, (nome, ho, hl)
    subprocess.run(
        [str(MOBIPEG), "-hide_banner", "-loglevel", "error", "-y",
         "-i", str(leg), "-i", str(orig),
         "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "pcm_s16le",
         "-mo_audio", "codebook", str(out)], check=True)
    hn = header(out)
    for k in ("frames", "w", "h", "fps", "audio_flag", "canais", "taxa"):
        assert hn[k] == ho[k], (nome, k, hn, ho)
    assert probe_audio(out).startswith("vx_audio"), (nome, probe_audio(out))
    r1, c1, a = decode_audio(orig)
    r2, c2, b = decode_audio(out)
    assert (r1, c1) == (r2, c2) and len(a) == len(b), (nome, len(a), len(b))
    corr = (sum(x * y for x, y in zip(a, b)) /
            math.sqrt(sum(x * x for x in a) * sum(y * y for y in b)))
    assert corr > 0.9, (nome, corr)
    print(f"{nome}: {leg.stat().st_size:,} -> {out.stat().st_size:,} bytes "
          f"(original {orig.stat().st_size:,}); áudio vx_audio "
          f"{hn['taxa']}Hz/{hn['canais']}ch preservado, "
          f"{len(a) // c1:,} amostras, correlação {corr:.3f}")


def xdelta(args):
    return subprocess.run(["xdelta3", *args], capture_output=True, text=True)


def main() -> int:
    if not MOBIPEG.exists():
        raise SystemExit(f"mobipeg não encontrado em {MOBIPEG} "
                         "(defina MOBIPEG_FFMPEG)")
    videos_sem_borroes()
    for nome in VIDEOS:
        remux_audio(nome)

    # Estágio v1 + vídeos novos, reempacota, reaplica banner da v2.
    if STAGE.exists():
        shutil.rmtree(STAGE)
    shutil.copytree(ROOT / "build" / "final_arquivos", STAGE)
    for nome in VIDEOS:
        dest = STAGE / "movie" / nome
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(VID_OUT / nome, dest)
    sem_banner = ROOT / "build" / "_v3_2_sem_banner.nds"
    subprocess.run([str(PY), str(ROOT / "scripts" / "03_reempacotar.py"),
                    str(ORIG), str(STAGE), str(sem_banner)], check=True)
    banner = carregar("19_montar_v2_banner.py", "banner_v2")
    v32 = banner.editar_banner(sem_banner.read_bytes())
    banner.conferir(v32, "v3.2")
    sem_banner.unlink()
    V32.write_bytes(v32)
    print(f"build v3.2: {V32} ({len(v32):,} bytes)")

    # Prova: só os 5 vídeos diferem da v3.1.
    sys.path.insert(0, str(ROOT / ".venv" / "lib"))
    import ndspy.rom
    r31 = ndspy.rom.NintendoDSRom.fromFile(str(V31))
    r32 = ndspy.rom.NintendoDSRom.fromFile(str(V32))
    assert len(r31.files) == len(r32.files)
    diferem = []
    for i in range(len(r31.files)):
        if r31.files[i] != r32.files[i]:
            nome = r31.filenames.filenameOf(i) or f"_sem_nome/{i:04d}.bin"
            diferem.append(nome)
            assert r32.files[i] == (VID_OUT / Path(nome).name).read_bytes()
    esperado = sorted(f"movie/{n}" for n in VIDEOS)
    assert sorted(diferem) == esperado, diferem
    assert r31.iconBanner == r32.iconBanner
    assert r31.arm9 == r32.arm9 and r31.arm7 == r32.arm7
    print("v3.1 x v3.2: só os 5 vídeos diferem; banner/arm9/arm7 idênticos")

    # Patch contra a original exata + validações.
    assert xdelta(["-f", "-e", "-s", str(ORIG), str(V32),
                   str(PATCH)]).returncode == 0
    aplicado = ROOT / "build" / "_v3_2_aplicado.nds"
    assert xdelta(["-f", "-d", "-s", str(ORIG), str(PATCH),
                   str(aplicado)]).returncode == 0
    assert aplicado.read_bytes() == v32
    aplicado.unlink()
    print(f"patch {PATCH.name}: {PATCH.stat().st_size:,} bytes; "
          "aplicado em cópia limpa reproduz a v3.2 byte a byte")
    errado = ROOT / "build" / "_v3_2_errado.nds"
    r = xdelta(["-f", "-d", "-s", str(V31), str(PATCH), str(errado)])
    errado.unlink(missing_ok=True)
    assert r.returncode != 0, "patch aceitou a ROM v3.1 como base!"
    print("patch recusa a ROM já traduzida (base tem de ser a original)")

    # LEIA-ME/RELATORIO a partir dos da v3.1.
    with zipfile.ZipFile(ZIP_V31) as z:
        leia = z.read("LEIA-ME.txt").decode("utf-8")
        rel = z.read("RELATORIO.txt").decode("utf-8")
        tabelas = {n: z.read(n) for n in z.namelist()
                   if n.startswith("tabelas/")}
    leia = (leia.replace("versão 3.1", "versão 3.2")
            .replace("999_ptbr_v3.1.xdelta", "999_ptbr_v3.2.xdelta")
            .replace("999_ptbr_v3.1.nds", "999_ptbr_v3.2.nds")
            .replace("(nem sobre a v1/v2/v3: o patch da v3.1 recusa "
                     "outra base).",
                     "(nem sobre a v1/v2/v3/v3.1: o patch da v3.2 "
                     "recusa outra base)."))
    leia += ("\nNOVIDADE DA V3.2: vídeos sem borrões.\n"
             "A pedido do Thiago, a edição dos 5 vídeos legendados foi\n"
             "refeita deixando as palavras em inglês de fundo, com as\n"
             "legendas em português por cima (base inferior, amarelo\n"
             "queimado com contorno preto, sem tarja). Na v3/v3.1 o\n"
             "texto em inglês era apagado e a limpeza deixava borrões\n"
             "sobre as palavras/arte; na v3.2 o fundo original fica\n"
             "intacto e só a legenda entra por cima. Áudio original\n"
             "preservado nos 5 vídeos, como na v3.1.\n")
    rel = (rel.replace("PT-BR v3.1", "PT-BR v3.2")
           .replace("999_ptbr_v3.1.xdelta", "999_ptbr_v3.2.xdelta")
           .replace("NOVIDADE DA V3.1\n",
                    "NOVIDADE DA V3.2\n"
                    "- Vídeos sem borrões: a pedido do Thiago, os 5\n"
                    "  vídeos legendados foram refeitos a partir dos\n"
                    "  frames originais intactos, DEIXANDO as palavras\n"
                    "  em inglês de fundo e queimando só a legenda\n"
                    "  PT-BR por cima (base inferior, amarelo queimado\n"
                    "  #FFBE00 + contorno preto, sem tarja; mesmos\n"
                    "  blocos, textos e timing da v3.1). O texto em\n"
                    "  inglês de fundo foi mantido de propósito, para\n"
                    "  não deixar os borrões de limpeza da v3/v3.1\n"
                    "  sobre as palavras/arte — inclusive o painel\n"
                    "  RED da abertura, que volta a mostrar \"VACANT\"\n"
                    "  (a legenda \"Procure uma saída...\" cobre o\n"
                    "  sentido). Áudio original embutido (vx_audio)\n"
                    "  preservado pelo mesmo remux da v3.1\n"
                    "  (scripts/25_montar_v3_2_sem_borroes.py). Em\n"
                    "  relação à v3.1, só os 5 arquivos de vídeo\n"
                    "  mudaram.\n\n"
                    "NOVIDADE DA V3.1\n"))
    assert "versão 3.2" in leia and "NOVIDADE DA V3.2" in rel

    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(PATCH, "999_ptbr_v3.2.xdelta")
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
    print("sha256 v3.2:", hashlib.sha256(v32).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
