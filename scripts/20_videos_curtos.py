#!/usr/bin/env python3
"""Legenda PT-BR os vídeos curtos seekawayout_010 e youfoundit_010 (999 DS).

Estilo padronizado do Thiago (v3): legenda clássica fixa na base inferior,
amarelo queimado forte (#FFBE00) + contorno preto, fonte grande e definida,
SEM tarja/caixa escura atrás. Posição/tamanho idênticos nos dois vídeos:
  - fonte Liberation Sans Bold 18 px, centrada horizontalmente (cx=128);
  - baseline a 14 px da borda inferior (y=178 no frame 256x192);
  - uma linha (os dois textos cabem; quebra em 2 linhas cresceria p/ cima).
O texto EN é apagado por completo (fundo preto) e o timing acompanha o
bloco original, medido frame a frame nos frames decodificados:

seekawayout_010.mods — 115 frames, 15 fps, 256x192, sem áudio.
  f0 preto; f1-47 luz/olhos/partículas (sem texto, mantidos do original);
  f48-51 partículas se concentram (sem texto legível, mantidos);
  f52-54 partículas formam "SEEK A WAY OUT!" (legível em f54);
  f55-100 texto assentado com pulso de brilho (estático f76-100);
  f101-109 blur/fade-out; f110-114 preto.
  -> PT: fundo original até f51; f52-54 nuvem de partículas borrada
     (destrói as letras EN) desvanecendo p/ preto; legenda entra com
     fade-in f52-55, fica até f105, fade-out f106-109, preto f110-114.

youfoundit_010.mods — 136 frames, 20 fps, 256x192, sem áudio.
  f0 preto; f1-41 "YOU FOUND IT" entra esticado/comprimindo (legível ~f34);
  f42-86 assentado (estático f71-86); f87-96 glitch/estática come o texto;
  f97-119 faixa de estática desvanecendo; f120-135 preto.
  -> PT: fundo preto o tempo todo; legenda entra com fade-in f1-14
     (espelhando o brilho original), fica até f96, fade-out f97-119
     (espelhando o desvanecer da faixa), preto f120-135.

Método (mesma rota do Avalon, scripts/subtitle_movie.py daquele projeto):
decodifica com o ffmpeg do sistema (decoder Mobiclip) convertendo os
planos YCgCo p/ RGB; desenha a legenda; converte RGB -> planos YCgCo
(U=Cg, V=Co, 4:2:0) e re-encoda com o mobipeg usando -mobiclip 2
-moflex 0 (tabelas MODS do DS; moflex=1 trava o jogo), qp=18, mesmos
fps/dimensões/contagem de frames dos originais.

Uso (a partir da raiz do projeto):
  <python com numpy+Pillow> scripts/20_videos_curtos.py [--qp 18]
Requer: ffmpeg/ffprobe no PATH, mobipeg em
~/workspace/avalon-code-revisao/tools_local/mobipeg/ffmpeg
(ou MOBIPEG_FFMPEG), numpy, Pillow.
Saídas: build/videos_v3/seekawayout_010.mods, build/videos_v3/youfoundit_010.mods
e a folha de prova build/videos_v3/folha_seek_youfound.png (antes/depois).
"""
from __future__ import annotations
import argparse, json, os, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 256, 192
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOVIE_DIR = os.path.join(ROOT, "extraido", "movie")
OUT_DIR = os.path.join(ROOT, "build", "videos_v3")
MOBIPEG = os.environ.get(
    "MOBIPEG_FFMPEG",
    os.path.expanduser("~/workspace/avalon-code-revisao/tools_local/mobipeg/ffmpeg"))
FONT_PATH = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

# --- estilo padronizado da legenda (igual nos dois vídeos) ---
FONT_SIZE = 18                 # px
BASELINE_Y = H - 14            # baseline a 14 px da borda inferior -> y=178
CENTER_X = W // 2              # centrado horizontalmente
TEXT_COLOR = (255, 190, 0)     # amarelo queimado forte #FFBE00
                               # (decodificado ~ (191,175,70): a
                               # subamostragem de croma 4:2:0 do
                               # Mobiclip lava o amarelo puro)
OUTLINE_COLOR = (0, 0, 0)      # contorno preto, sem tarja/caixa
SS = 4                         # supersampling do desenho

VIDEOS = {
    "seekawayout_010": {"text": "PROCURE UMA SAÍDA!", "fps": 15},
    "youfoundit_010": {"text": "VOCÊ ACHOU", "fps": 20},
}


# ---------- cor YCgCo (Mobiclip DS), igual à rota do Avalon ----------
def planes_to_rgb(data: bytes) -> np.ndarray:
    fs = W * H * 3 // 2
    n = len(data) // fs
    out = np.empty((n, H, W, 3), np.uint8)
    for i in range(n):
        f = np.frombuffer(data[i * fs:(i + 1) * fs], np.uint8)
        Y = f[:W * H].reshape(H, W).astype(np.int16)
        U = f[W * H:W * H + W * H // 4].reshape(H // 2, W // 2).astype(np.int16) - 128
        V = f[W * H + W * H // 4:].reshape(H // 2, W // 2).astype(np.int16) - 128
        Cg = np.repeat(np.repeat(U, 2, 0), 2, 1)
        Co = np.repeat(np.repeat(V, 2, 0), 2, 1)
        tmp = Y - (Cg >> 1)
        out[i, :, :, 1] = np.clip(Cg + tmp, 0, 255)
        out[i, :, :, 2] = np.clip(tmp - (Co >> 1), 0, 255)
        out[i, :, :, 0] = np.clip(out[i, :, :, 2].astype(np.int16) + Co, 0, 255)
    return out


def rgb_to_planes(rgb: np.ndarray) -> bytes:
    r, g, b = (rgb[:, :, i].astype(np.int16) for i in range(3))
    Co = r - b
    tmp = b + (Co >> 1)
    Cg = g - tmp
    Y = tmp + (Cg >> 1)

    def sub(a):
        a = a.reshape(H // 2, 2, W // 2, 2).mean(axis=(1, 3))
        return np.clip(np.round(a) + 128, 0, 255).astype(np.uint8)
    return (np.clip(Y, 0, 255).astype(np.uint8).tobytes()
            + sub(Cg).tobytes() + sub(Co).tobytes())


def decode(mods_path: str) -> np.ndarray:
    with tempfile.NamedTemporaryFile(suffix=".yuv", delete=False) as t:
        tmp = t.name
    try:
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-i", mods_path, "-c:v", "rawvideo",
                        "-pix_fmt", "yuv420p", tmp],
                       check=True, stderr=subprocess.DEVNULL)
        return planes_to_rgb(open(tmp, "rb").read())
    finally:
        os.unlink(tmp)


def encode(frames: np.ndarray, out_path: str, fps: int, qp: int) -> None:
    if not os.path.exists(MOBIPEG):
        raise SystemExit(f"mobipeg não encontrado em {MOBIPEG} "
                         "(defina MOBIPEG_FFMPEG)")
    data = b"".join(rgb_to_planes(f) for f in frames)
    # -mobiclip 2 -moflex 0: tabelas MODS (DS). moflex=1 (Wii/3DS) trava
    # o player do jogo — nunca usar.
    p = subprocess.Popen([MOBIPEG, "-hide_banner", "-loglevel", "error", "-y",
                          "-f", "rawvideo", "-pix_fmt", "yuv420p",
                          "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                          "-an", "-c:v", "mobiclip", "-mobiclip", "2",
                          "-moflex", "0", "-qp", str(qp), out_path],
                         stdin=subprocess.PIPE)
    p.communicate(data)
    if p.returncode != 0:
        raise SystemExit(f"mobipeg falhou (código {p.returncode})")


def probe(mods_path: str) -> dict:
    out = subprocess.run(
        ["ffprobe", "-hide_banner", "-loglevel", "error", "-count_frames",
         "-select_streams", "v:0", "-show_entries",
         "stream=codec_name,width,height,r_frame_rate,nb_read_frames",
         "-of", "json", mods_path],
        check=True, capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return {"codec": s["codec_name"], "width": s["width"],
            "height": s["height"], "fps": int(num) / int(den),
            "frames": int(s["nb_read_frames"])}


# ---------- legenda fixa na base inferior ----------
def text_mask(text: str) -> np.ndarray:
    """Máscara 0..1 do texto no estilo padronizado (frame inteiro)."""
    font = ImageFont.truetype(FONT_PATH, FONT_SIZE * SS)
    width = font.getlength(text)
    pad = 4 * SS
    canvas_w = int(width) + 2 * pad
    canvas_h = int(FONT_SIZE * 2.4 * SS)
    base = int(FONT_SIZE * 1.6 * SS)          # baseline dentro do canvas
    im = Image.new("L", (canvas_w, canvas_h), 0)
    ImageDraw.Draw(im).text((pad, base), text, font=font, fill=255,
                            anchor="ls")
    im = im.resize((round(canvas_w / SS), round(canvas_h / SS)),
                   Image.LANCZOS)
    mask = np.zeros((H, W), np.float32)
    x0 = round(CENTER_X - im.width / 2)
    y0 = round(BASELINE_Y - base / SS)
    a = np.asarray(im).astype(np.float32) / 255.0
    xs, xe = max(0, x0), min(W, x0 + im.width)
    ys, ye = max(0, y0), min(H, y0 + im.height)
    mask[ys:ye, xs:xe] = a[ys - y0:ye - y0, xs - x0:xe - x0]
    return mask


def draw_subtitle(bg: np.ndarray, mask: np.ndarray,
                  alpha: float) -> np.ndarray:
    """Amarelo queimado + contorno preto sobre bg, sem tarja/caixa."""
    if alpha <= 0:
        return bg.copy()
    # contorno: máscara dilatada ~1 px, suavizada
    dil = Image.fromarray((mask * 255).astype(np.uint8)) \
        .filter(ImageFilter.MaxFilter(3)) \
        .filter(ImageFilter.GaussianBlur(0.6))
    outline = np.asarray(dil).astype(np.float32) / 255.0
    out = bg.astype(np.float32)
    oa = (outline * alpha)[..., None]
    out = out * (1 - oa) + np.array(OUTLINE_COLOR, np.float32) * oa
    ma = (mask * alpha)[..., None]
    out = out * (1 - ma) + np.array(TEXT_COLOR, np.float32) * ma
    return np.clip(out, 0, 255).astype(np.uint8)


def interp_alpha(frame: int, keys: list[tuple[int, float]]) -> float:
    """Alpha por interpolação linear entre (frame, alpha) medidos."""
    if frame <= keys[0][0]:
        return keys[0][1]
    for (f0, a0), (f1, a1) in zip(keys, keys[1:]):
        if frame <= f1:
            return a0 + (a1 - a0) * (frame - f0) / max(1, f1 - f0)
    return keys[-1][1]


BLACK = np.zeros((H, W, 3), np.uint8)


def build_seek(orig: np.ndarray, mask: np.ndarray) -> np.ndarray:
    out = orig.copy()
    # f52-54: borra forte a nuvem de partículas (apaga as letras EN que
    # se formam nela) e desvanece p/ preto enquanto a legenda entra.
    for f, keep in ((52, 0.55), (53, 0.32), (54, 0.14)):
        blurred = Image.fromarray(orig[f]) \
            .filter(ImageFilter.GaussianBlur(7))
        bg = (np.asarray(blurred).astype(np.float32) * keep)
        out[f] = draw_subtitle(np.clip(bg, 0, 255).astype(np.uint8), mask,
                               interp_alpha(f, [(52, 0.35), (55, 1.0)]))
    # f55-105 legenda fixa sobre preto; f106-109 fade-out; f110-114 preto
    for f in range(55, len(orig)):
        alpha = interp_alpha(f, [(55, 1.0), (105, 1.0), (106, 0.8),
                                 (107, 0.55), (108, 0.3), (109, 0.1),
                                 (110, 0.0)])
        out[f] = draw_subtitle(BLACK, mask, alpha)
    return out


def build_youfound(orig: np.ndarray, mask: np.ndarray) -> np.ndarray:
    out = np.zeros_like(orig)          # fundo preto: texto EN apagado
    for f in range(1, len(orig)):
        # fade-in espelha o brilho máximo medido (f1:92, f4:151, f10:187,
        # f14:255); fade-out espelha o desvanecer da faixa de estática
        # (média da faixa f97:61 ... f116:11, f119:~0).
        alpha = interp_alpha(f, [(1, 0.36), (4, 0.59), (10, 0.73),
                                 (14, 1.0), (96, 1.0), (104, 0.95),
                                 (108, 0.8), (112, 0.55), (116, 0.2),
                                 (119, 0.0)])
        out[f] = draw_subtitle(BLACK, mask, alpha)
    return out


BUILDERS = {"seekawayout_010": build_seek, "youfoundit_010": build_youfound}
# instantes da folha de prova (antes/depois lado a lado)
SHEET_FRAMES = {
    "seekawayout_010": [20, 46, 51, 52, 54, 55, 80, 106, 108, 110],
    "youfoundit_010": [1, 6, 14, 30, 42, 75, 90, 100, 110, 116, 120],
}


def proof_sheet(pairs: dict, out_path: str) -> None:
    """Folha com frames antes/depois lado a lado em vários instantes."""
    blocks = []
    for name, (orig, new) in pairs.items():
        for f in SHEET_FRAMES[name]:
            blocks.append((f"{name} f{f}  antes | depois", orig[f], new[f]))
    bw, bh, label_h = W * 2 + 8, H + 18, 16
    cols = 2
    rows = (len(blocks) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * bw + 8, rows * bh + 8), (32, 32, 32))
    d = ImageDraw.Draw(sheet)
    for k, (label, before, after) in enumerate(blocks):
        x = 8 + (k % cols) * bw
        y = 8 + (k // cols) * bh
        d.text((x, y), label, fill=(255, 255, 0))
        sheet.paste(Image.fromarray(before), (x, y + label_h))
        sheet.paste(Image.fromarray(after), (x + W + 4, y + label_h))
    sheet.save(out_path)
    print(f"folha de prova: {out_path} ({sheet.width}x{sheet.height})")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--qp", type=int, default=18)
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)

    pairs = {}
    for name, cfg in VIDEOS.items():
        src = os.path.join(MOVIE_DIR, name + ".mods")
        dst = os.path.join(OUT_DIR, name + ".mods")
        info_src = probe(src)
        assert info_src["fps"] == cfg["fps"], (name, info_src)
        orig = decode(src)
        assert len(orig) == info_src["frames"], (name, len(orig), info_src)
        mask = text_mask(cfg["text"])
        ys, xs = np.where(mask > 0.4)
        print(f"{name}: {len(orig)} frames {W}x{H}@{cfg['fps']}fps "
              f"texto={cfg['text']!r} legenda bbox x{xs.min()}-{xs.max()} "
              f"y{ys.min()}-{ys.max()} baseline={BASELINE_Y}")
        new = BUILDERS[name](orig, mask)
        encode(new, dst, cfg["fps"], args.qp)
        # validação: decodifica de volta e confere estrutura
        info_dst = probe(dst)
        back = decode(dst)
        assert info_dst == {**info_src}, (name, info_src, info_dst)
        assert len(back) == len(orig), (name, len(back), len(orig))
        print(f"  {os.path.getsize(src)} -> {os.path.getsize(dst)} bytes "
              f"(qp={args.qp}); validado: {info_dst}")
        pairs[name] = (orig, back)

    proof_sheet(pairs, os.path.join(OUT_DIR, "folha_seek_youfound.png"))


if __name__ == "__main__":
    main()
