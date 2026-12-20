#!/usr/bin/env python3
"""Monta a v3.1 da tradução PT-BR de 999 (DS): correção do áudio.

Problema (print/teste do Thiago): a abertura legendada da v3 ficou
SEM ÁUDIO. Causa: os MODS do 999 têm áudio embutido (vx_audio,
estéreo; header +0x18: flag=1, canais=2, +0x1C: taxa de amostragem),
mas a auditoria usou o ffprobe do sistema, que não reconhece o codec
vx_audio e reportou "sem áudio embutido". A re-codificação da v3
(scripts 20-22) alimentou só frames crus com -an, então os 5 vídeos
saíram mudos (header de áudio zerado).

Correção: remux de cada vídeo legendado da v3 (vídeo em copy, sem
re-codificar — legendas idênticas) com o áudio do MODS original
decodificado para PCM e re-codificado pelo muxer mobipeg no codec
original (-mo_audio codebook = vx_audio). O muxer não aceita stream
copy do áudio comprimido. Validações: header de áudio igual ao
original (flag/canais/taxa), mesmos frames/fps/dimensões, pacotes de
vídeo idênticos aos da v3, áudio decodificado com mesmo número de
amostras e correlação alta com o original.

Depois: estágio = build/final_arquivos (v1) + 5 vídeos corrigidos,
reempacota, reaplica banner da v2, prova que só os 5 vídeos diferem
da v3, patch contra a ROM original exata e zip v3.1 no formato
anterior. Sem push.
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

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "original" / "999_usa.nds"
V3 = ROOT / "build" / "999_ptbr_v3.nds"
V31 = ROOT / "build" / "999_ptbr_v3.1.nds"
PATCH = ROOT / "build" / "999_ptbr_v3.1.xdelta"
STAGE = ROOT / "build" / "v3_1_arquivos"
VID_IN = ROOT / "build" / "videos_v3"
VID_OUT = ROOT / "build" / "videos_v3_1"
ZIP_V3 = ROOT.parent / "your_files" / "999_ptbr_v3.zip"
ZIP = ROOT.parent / "your_files" / "999_ptbr_v3.1.zip"
PY = ROOT / ".venv" / "bin" / "python"
if not PY.exists():
    PY = Path(sys.executable)
MOBIPEG = Path(os.environ.get(
    "MOBIPEG_FFMPEG",
    os.path.expanduser(
        "~/workspace/avalon-code-revisao/tools_local/mobipeg/ffmpeg")))
FFPROBE = MOBIPEG.with_name("ffprobe")

VIDEOS = ["opening_demo_010.mods", "prea_010.mods", "preb_010.mods",
          "seekawayout_010.mods", "youfoundit_010.mods"]


def header(p: Path) -> dict:
    d = p.read_bytes()[:0x30]
    assert d[:6] == b"MODSN3", p
    frames, w, h = struct.unpack_from("<III", d, 8)
    return {"frames": frames, "w": w, "h": h, "fps": d[23],
            "audio_flag": struct.unpack_from("<H", d, 0x18)[0],
            "canais": struct.unpack_from("<H", d, 0x1A)[0],
            "taxa": struct.unpack_from("<I", d, 0x1C)[0]}


def probe_audio(p: Path) -> str:
    out = subprocess.run(
        [str(FFPROBE), "-hide_banner", "-loglevel", "error",
         "-select_streams", "a:0", "-show_entries",
         "stream=codec_name,sample_rate,channels", "-of", "csv=p=0",
         str(p)], capture_output=True, text=True, check=True).stdout.strip()
    return out


def decode_audio(p: Path) -> tuple[int, int, tuple]:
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


def remux(nome: str) -> None:
    orig = ROOT / "extraido" / "movie" / nome
    leg = VID_IN / nome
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
          f"{hn['taxa']}Hz/{hn['canais']}ch restaurado, "
          f"{len(a) // c1:,} amostras, correlação {corr:.3f}")


def carregar_banner():
    spec = importlib.util.spec_from_file_location(
        "banner_v2", ROOT / "scripts" / "19_montar_v2_banner.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def xdelta(args):
    return subprocess.run(["xdelta3", *args], capture_output=True, text=True)


def main() -> int:
    VID_OUT.mkdir(parents=True, exist_ok=True)
    for nome in VIDEOS:
        remux(nome)

    # Estágio v1 + vídeos corrigidos, reempacota, reaplica banner.
    if STAGE.exists():
        shutil.rmtree(STAGE)
    shutil.copytree(ROOT / "build" / "final_arquivos", STAGE)
    for nome in VIDEOS:
        dest = STAGE / "movie" / nome
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(VID_OUT / nome, dest)
    sem_banner = ROOT / "build" / "_v3_1_sem_banner.nds"
    subprocess.run([str(PY), str(ROOT / "scripts" / "03_reempacotar.py"),
                    str(ORIG), str(STAGE), str(sem_banner)], check=True)
    banner = carregar_banner()
    v31 = banner.editar_banner(sem_banner.read_bytes())
    banner.conferir(v31, "v3.1")
    sem_banner.unlink()
    V31.write_bytes(v31)
    print(f"build v3.1: {V31} ({len(v31):,} bytes)")

    # Prova: só os 5 vídeos diferem da v3.
    sys.path.insert(0, str(ROOT / ".venv" / "lib"))
    import ndspy.rom
    r3 = ndspy.rom.NintendoDSRom.fromFile(str(V3))
    r31 = ndspy.rom.NintendoDSRom.fromFile(str(V31))
    assert len(r3.files) == len(r31.files)
    diferem = []
    for i in range(len(r3.files)):
        if r3.files[i] != r31.files[i]:
            nome = r3.filenames.filenameOf(i) or f"_sem_nome/{i:04d}.bin"
            diferem.append(nome)
            assert r31.files[i] == (VID_OUT / Path(nome).name).read_bytes()
    esperado = sorted(f"movie/{n}" for n in VIDEOS)
    assert sorted(diferem) == esperado, diferem
    assert r3.iconBanner == r31.iconBanner
    assert r3.arm9 == r31.arm9 and r3.arm7 == r31.arm7
    print("v3 x v3.1: só os 5 vídeos diferem; banner/arm9/arm7 idênticos")

    # Patch contra a original exata + validações.
    assert xdelta(["-f", "-e", "-s", str(ORIG), str(V31),
                   str(PATCH)]).returncode == 0
    aplicado = ROOT / "build" / "_v3_1_aplicado.nds"
    assert xdelta(["-f", "-d", "-s", str(ORIG), str(PATCH),
                   str(aplicado)]).returncode == 0
    assert aplicado.read_bytes() == v31
    aplicado.unlink()
    print(f"patch {PATCH.name}: {PATCH.stat().st_size:,} bytes; "
          "aplicado em cópia limpa reproduz a v3.1 byte a byte")
    r = xdelta(["-f", "-d", "-s", str(V3), str(PATCH),
                str(ROOT / "build" / "_v3_1_errado.nds")])
    (ROOT / "build" / "_v3_1_errado.nds").unlink(missing_ok=True)
    assert r.returncode != 0, "patch aceitou a ROM v3 como base!"
    print("patch recusa a ROM já traduzida (base tem de ser a original)")

    # LEIA-ME/RELATORIO a partir dos da v3.
    with zipfile.ZipFile(ZIP_V3) as z:
        leia = z.read("LEIA-ME.txt").decode("utf-8")
        rel = z.read("RELATORIO.txt").decode("utf-8")
        tabelas = {n: z.read(n) for n in z.namelist()
                   if n.startswith("tabelas/")}
    leia = (leia.replace("versão 3", "versão 3.1")
            .replace("999_ptbr_v3.xdelta", "999_ptbr_v3.1.xdelta")
            .replace("999_ptbr_v3.nds", "999_ptbr_v3.1.nds")
            .replace("correções futuras (v4...)",
                     "correções futuras (v4...)")
            .replace("(nem sobre a v1/v2: o patch da v3 recusa outra base).",
                     "(nem sobre a v1/v2/v3: o patch da v3.1 recusa "
                     "outra base)."))
    leia += ("\nNOVIDADE DA V3.1: correção do áudio dos vídeos "
             "legendados.\nA v3 saiu com os 5 vídeos mudos (o áudio é "
             "embutido nos arquivos\nde vídeo e tinha sido perdido na "
             "re-codificação); a v3.1 restaura\na narração/música "
             "original nos 5 vídeos, com as mesmas legendas.\n")
    rel = (rel.replace("PT-BR v3", "PT-BR v3.1")
           .replace("999_ptbr_v3.xdelta", "999_ptbr_v3.1.xdelta")
           .replace("NOVIDADE DA V3\n",
                    "NOVIDADE DA V3.1\n"
                    "- Correção do áudio dos vídeos: os MODS do 999 têm "
                    "áudio\n  embutido (vx_audio estéreo), mas a "
                    "re-codificação da v3\n  alimentou só os frames e os "
                    "5 vídeos saíram mudos\n  (relatado pelo Thiago no "
                    "teste). A v3.1 remuxa cada\n  vídeo legendado (sem "
                    "re-codificar a imagem) com o áudio\n  do arquivo "
                    "original, re-codificado no codec original\n  "
                    "(scripts/24_montar_v3_1_audio.py). Em relação à v3, "
                    "só\n  os 5 arquivos de vídeo mudaram.\n\n"
                    "NOVIDADE DA V3\n"))
    assert "versão 3.1" in leia and "NOVIDADE DA V3.1" in rel

    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(PATCH, "999_ptbr_v3.1.xdelta")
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
    print("sha256 v3.1:", hashlib.sha256(v31).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
