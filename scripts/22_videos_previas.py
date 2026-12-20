#!/usr/bin/env python3
"""Legenda PT-BR dos vídeos de prévia prea_010/preb_010 (999 DS, v3).

Padrão de estilo (Thiago): legenda clássica fixa na base inferior, centrada,
baseline da última linha a 14 px da borda inferior (y=178 em 256x192),
Liberation Sans Bold 18 px, centrada (cx=128), até 2 linhas crescendo
para cima (espaçamento 20 px), amarelo queimado #FFBE00 com contorno
preto ~1 px, SEM tarja. (Convenção fechada nos vídeos curtos da v3.)
O texto EN queimado nos frames é apagado onde viável (máscara por contraste
local + inpainting por convolução normalizada) e a legenda PT-BR entra na
base acompanhando o timing de cada bloco original.

Blocos conferidos frame a frame (331 frames, 15 fps, 256x192, sem áudio):
  prea: f1-63    "Unfortunately, that's the wrong answer. Actually... I'm Santa."
        f68-110  "Wings... ...staff..." + vertical "Is there any other exit?"
        f111-151 "Laboratory / Are you just gonna give up, just like that!?"
        f152-203 vertical "Hang in there, June..."
        f269-319 "Now, it is time. Let our game begin." (+ streak f320-330)
  preb: f1-63    "Seek a way out... Seek a door that carries a 【9】."
        f68-110  "April 14th 1912..." + vertical "Titanic" (idêntico, mantido)
        f111-151 "【Gordain】 Is this...a dead body!?" (【Gordain】 mantido)
        f152-199 vertical "Who do you think did it?"
        f269-319 mesmo fecho.
  Diegéticos sem texto legível mantidos: números de sangue nas portas,
  placa "3rd class" (parcial, atrás do texto), cartões de f198.

Método: decodifica com o ffmpeg do sistema (Mobiclip, planos YCgCo),
apaga o EN, desenha a legenda na base e re-codifica com o mobipeg
(-mobiclip 2 -moflex 0, tabelas DS; NUNCA moflex=1), qp 18, mesmos
fps/dimensões/contagem de frames. Valida decodificando a saída e gera
a folha de prova build/videos_v3/folha_previas.png (antes/depois).

Uso: python3 scripts/22_videos_previas.py [--qp 18]
Requer: ffmpeg no PATH, mobipeg (MOBIPEG_FFMPEG ou caminho padrão do
projeto Avalon), numpy, Pillow, fontes Liberation Sans Bold + Noto Sans CJK
(só para os glifos 【】).
"""
from __future__ import annotations
import argparse, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 256, 192, 15
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOBIPEG = os.environ.get(
    "MOBIPEG_FFMPEG",
    os.path.expanduser("~/workspace/avalon-code-revisao/tools_local/mobipeg/ffmpeg"))
FONT_PATH = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_SIZE = 18
BASELINE = H - 14          # 178: baseline da última linha
LINE_SPACING = 20
MAX_WIDTH = 248
YELLOW = (255, 190, 0)     # amarelo queimado #FFBE00
OUTLINE = (0, 0, 0)
SS = 4                     # supersampling do desenho da legenda

# Cues: (frame_inicial, frame_final, [linhas], fade_in_frames, fade_out_frames)
CUES = {
    "prea_010": [
        (1, 12, ["Infelizmente,"], 7, 2),
        (13, 25, ["Infelizmente, essa é", "a resposta errada."], 7, 2),
        (26, 63, ["Na verdade...", "eu sou o Santa."], 15, 7),
        (68, 110, ["Asas... ...cajado...", "Existe alguma outra saída?"], 8, 5),
        (111, 122, ["Laboratório"], 7, 3),
        (123, 151, ["Você vai simplesmente", "desistir, assim do nada!?"], 6, 5),
        (152, 203, ["Aguenta firme aí, June..."], 7, 7),
        (269, 288, ["Agora, chegou a hora."], 15, 1),
        (289, 324, ["Agora, chegou a hora.", "Que o nosso jogo comece."], 1, 7),
    ],
    "preb_010": [
        (1, 25, ["Procure uma saída..."], 7, 2),
        (26, 63, ["Procure uma porta que", "tenha um 【9】."], 15, 7),
        (68, 110, ["14 de abril de 1912... Titanic"], 8, 5),
        (111, 151, ["【Gordain】", "Isso é... um cadáver!?"], 7, 5),
        (152, 199, ["Quem você acha que fez isso?"], 7, 7),
        (269, 288, ["Agora, chegou a hora."], 15, 1),
        (289, 324, ["Agora, chegou a hora.", "Que o nosso jogo comece."], 1, 7),
    ],
}
PROOF = {
    "prea_010": [(50, "abertura"), (80, "Asas+saida"), (90, "Asas+saida"),
                 (125, "Laboratorio"), (140, "Laboratorio"),
                 (180, "June vertical"), (305, "fecho")],
    "preb_010": [(50, "abertura"), (80, "1912+Titanic"), (95, "1912+Titanic"),
                 (125, "Gordain"), (140, "Gordain"),
                 (185, "quem fez vertical"), (305, "fecho")],
}


# ---------- cor YCgCo (Mobiclip DS), idem subtitle_movie.py do Avalon ----------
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


def decode(path: str) -> np.ndarray:
    with tempfile.NamedTemporaryFile(suffix=".yuv", delete=False) as t:
        tmp = t.name
    try:
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-i", path, "-c:v", "rawvideo",
                        "-pix_fmt", "yuv420p", tmp],
                       check=True, stderr=subprocess.DEVNULL)
        return planes_to_rgb(open(tmp, "rb").read())
    finally:
        os.unlink(tmp)


def encode(frames: np.ndarray, out_path: str, qp: int) -> None:
    if not os.path.exists(MOBIPEG):
        raise SystemExit(f"mobipeg não encontrado em {MOBIPEG} "
                         "(defina MOBIPEG_FFMPEG)")
    data = b"".join(rgb_to_planes(f) for f in frames)
    # -mobiclip 2 -moflex 0: tabelas MODS (DS). moflex=1 (Wii/3DS) trava
    # o player do jogo no DS — nunca usar.
    p = subprocess.Popen([MOBIPEG, "-hide_banner", "-loglevel", "error", "-y",
                          "-f", "rawvideo", "-pix_fmt", "yuv420p",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-an", "-c:v", "mobiclip", "-mobiclip", "2",
                          "-moflex", "0", "-qp", str(qp), out_path],
                         stdin=subprocess.PIPE)
    p.communicate(data)
    if p.returncode != 0:
        raise SystemExit(f"mobipeg falhou (código {p.returncode})")


# ---------- apagar o EN: máscara por contraste + inpainting ----------
def _blur(a: np.ndarray, r: float) -> np.ndarray:
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(r))).astype(np.float32)


def _dilate(m: np.ndarray, r: int = 2) -> np.ndarray:
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8))
                      .filter(ImageFilter.MaxFilter(r * 2 + 1))) > 0


def inpaint(frame: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Preenche mask por convolução normalizada multiescala (sem cv2)."""
    if not mask.any():
        return frame
    pad = 28
    fp = np.pad(frame, ((pad, pad), (pad, pad), (0, 0)), mode="reflect")
    mp = np.pad(mask, ((pad, pad), (pad, pad)), mode="reflect")
    known = (~mp).astype(np.float32)
    img = fp.astype(np.float32)
    fills = []
    for r in (2, 5, 11, 21):
        kd = _blur(known * 255, r) / 255.0
        fill = np.empty_like(img)
        for c in range(3):
            fill[:, :, c] = _blur(img[:, :, c] * known, r) / np.maximum(kd, 1e-3)
        fills.append((kd, fill))
    res = fills[-1][1].copy()
    for kd, fill in reversed(fills[:-1]):
        sel = kd > 0.18
        res[sel] = fill[sel]
    out = img.copy()
    out[mp] = np.clip(res[mp], 0, 255)
    return np.clip(out[pad:-pad, pad:-pad], 0, 255).astype(np.uint8)


def erase_mask(frame: np.ndarray, name: str, i: int) -> np.ndarray:
    """Máscara do texto EN no frame i (regiões medidas frame a frame)."""
    f = frame.astype(int)
    mx = f.max(axis=2).astype(float)
    sat = mx - f.min(axis=2)
    lum = _blur(mx, 5)
    mask = np.zeros((H, W), bool)

    def dark(y0, y1, x0, x1):
        m = np.zeros((H, W), bool)
        m[y0:y1, x0:x1] = ((mx[y0:y1, x0:x1] < lum[y0:y1, x0:x1] - 22)
                           & (mx[y0:y1, x0:x1] < 175))
        return _dilate(m)

    def bright(y0, y1, x0, x1):
        m = np.zeros((H, W), bool)
        sub = ((mx[y0:y1, x0:x1] > lum[y0:y1, x0:x1] + 18)
               & (sat[y0:y1, x0:x1] < 95))
        sub |= (mx[y0:y1, x0:x1] > 150) & (sat[y0:y1, x0:x1] < 80)
        m[y0:y1, x0:x1] = sub
        return _dilate(m)

    if 68 <= i <= 112:                       # bloco B (+ crossfade p/ C)
        mask |= dark(45, 125, 0, 195)        # Wings.../April 14th
        if name == "prea_010":
            mask |= bright(0, H, 193, W)     # vertical "Is there any..."
        # preb: vertical "Titanic" é idêntico em PT-BR — mantido.
    if 109 <= i <= 151:                      # bloco C
        if name == "prea_010":
            mask |= bright(35, 105, 0, W)    # "Laboratory"
        # preb: "【Gordain】" é idêntico em PT-BR — mantido.
        mask |= dark(105, 165, 0, W)         # frase sob o título
    if 149 <= i <= 151:
        # fantasma do vertical na transição, só abaixo do título do bloco C
        mask |= bright(90, H, 190, W)
    if 152 <= i <= 203:
        # vertical June / Who do you... (cauda do fade até f203 nos dois)
        mask |= bright(0, H, 190, W)
    if 269 <= i <= 319:                      # fecho sobre fumaça
        mask |= bright(60, 130, 35, 225)
        m = np.zeros((H, W), bool)           # texto ainda fraco no fade-in
        m[60:130, 35:225] = ((mx[60:130, 35:225] > lum[60:130, 35:225] + 8)
                             & (sat[60:130, 35:225] < 60))
        mask |= _dilate(m)
    return mask


def clean_frame(frame: np.ndarray, name: str, i: int) -> np.ndarray:
    if i <= 56:
        return np.zeros_like(frame)          # abertura: fundo preto puro
    if 57 <= i <= 63:
        # Flash horizontal entrando: fundo é gradiente por linha; a mediana
        # da linha reconstrói o flash sem o texto EN.
        med = np.median(frame, axis=1).astype(np.uint8)
        bg = np.repeat(med[:, None, :], W, axis=1)
        return np.asarray(Image.fromarray(bg)
                          .filter(ImageFilter.GaussianBlur(2)))
    if 64 <= i <= 67:
        return frame.copy()                  # whiteout do flash, sem texto
    return inpaint(frame, erase_mask(frame, name, i))


# ---------- legenda na base ----------
_font = ImageFont.truetype(FONT_PATH, FONT_SIZE * SS)
_font_cjk = ImageFont.truetype(FONT_CJK, FONT_SIZE * SS)


def _char_font(ch: str):
    return _font_cjk if ch in "【】" else _font


def line_mask(text: str) -> np.ndarray:
    """Máscara (H,W) float 0..1 da linha centrada, baseline em BASELINE.
    Encolhe só em x se passar de MAX_WIDTH, mantendo a altura da fonte."""
    widths = [_char_font(ch).getlength(ch) / SS * (0.85 if ch in "【】" else 1.0)
              for ch in text]  # 【】 têm avanço largo demais na fonte CJK
    total = sum(widths)
    xscale = min(1.0, MAX_WIDTH / total) if total > MAX_WIDTH else 1.0
    if xscale < 0.85:
        print(f"  aviso: linha larga demais ({total:.0f}px, xscale "
              f"{xscale:.2f}): {text!r}", file=sys.stderr)
    im = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(im)
    x = (W - total * xscale) / 2 * SS
    for ch, w in zip(text, widths):
        if ch != " ":
            d.text((x, BASELINE * SS), ch, font=_char_font(ch),
                   fill=255, anchor="ls")
        x += w * xscale * SS
    if xscale < 1.0:
        small = im.resize((round(W * SS * xscale), H * SS), Image.LANCZOS)
        canvas = Image.new("L", (W * SS, H * SS), 0)
        canvas.paste(small, (round((W * SS - small.width) / 2), 0))
        im = canvas
    im = im.resize((W, H), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255.0


_mask_cache: dict = {}


def cue_mask(lines) -> np.ndarray:
    key = tuple(lines)
    if key not in _mask_cache:
        mask = np.zeros((H, W), np.float32)
        for li, text in enumerate(lines):
            m = line_mask(text)
            dy = (len(lines) - 1 - li) * LINE_SPACING
            if dy:
                m = np.vstack([m[dy:], np.zeros((dy, W), np.float32)])
            mask = np.maximum(mask, m)
        _mask_cache[key] = mask
    return _mask_cache[key]


def draw_subtitle(frame: np.ndarray, lines, alpha: float) -> np.ndarray:
    if alpha <= 0:
        return frame
    mask = cue_mask(lines)
    outline = np.clip(_blur(mask * 255, 1.0) / 255.0 * 1.5, 0, 1)  # ~1 px
    out = frame.astype(np.float32)
    a = (outline * alpha)[:, :, None]
    out = out * (1 - a) + np.array(OUTLINE, np.float32) * a
    a = (mask * alpha)[:, :, None]
    out = out * (1 - a) + np.array(YELLOW, np.float32) * a
    return np.clip(out, 0, 255).astype(np.uint8)


def cue_alpha(cue, i: int) -> float:
    start, end, _lines, fade_in, fade_out = cue
    if not (start <= i <= end):
        return 0.0
    a = 1.0
    if fade_in > 1 and i < start + fade_in:
        a = min(a, (i - start + 1) / fade_in)
    if fade_out > 1 and i > end - fade_out:
        a = min(a, (end - i + 1) / fade_out)
    return a


def process(name: str, frames: np.ndarray) -> np.ndarray:
    out = np.empty_like(frames)
    for i in range(len(frames)):
        fr = clean_frame(frames[i], name, i)
        for cue in CUES[name]:
            a = cue_alpha(cue, i)
            if a > 0:
                fr = draw_subtitle(fr, cue[2], a)
        out[i] = fr
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--qp", type=int, default=18)
    ap.add_argument("--entrada-dir", default=os.path.join(ROOT, "extraido/movie"))
    ap.add_argument("--saida-dir", default=os.path.join(ROOT, "build/videos_v3"))
    args = ap.parse_args()
    os.makedirs(args.saida_dir, exist_ok=True)

    proof_rows = []
    for name in ("prea_010", "preb_010"):
        src = os.path.join(args.entrada_dir, name + ".mods")
        dst = os.path.join(args.saida_dir, name + ".mods")
        frames = decode(src)
        print(f"{name}: {len(frames)} frames {W}x{H}@{FPS} "
              f"({os.path.getsize(src)} bytes)")
        out = process(name, frames)
        encode(out, dst, args.qp)
        back = decode(dst)
        ok = back.shape == frames.shape
        print(f"  -> {dst} ({os.path.getsize(dst)} bytes, qp={args.qp}); "
              f"re-decode {len(back)} frames {back.shape[2]}x{back.shape[1]} "
              f"({'OK' if ok else 'DIVERGE!'})")
        if not ok:
            raise SystemExit("contagem/dimensões divergem após re-encode")
        for idx, label in PROOF[name]:
            proof_rows.append((f"{name} f{idx} {label} antes", frames[idx]))
            proof_rows.append((f"{name} f{idx} {label} depois", back[idx]))

    cols = 4
    rows = (len(proof_rows) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W, rows * (H + 14)), (25, 25, 25))
    d = ImageDraw.Draw(sheet)
    for k, (label, im) in enumerate(proof_rows):
        x, y = (k % cols) * W, (k // cols) * (H + 14)
        sheet.paste(Image.fromarray(im), (x, y + 14))
        d.text((x + 3, y + 3), label, fill=(255, 255, 0))
    proof = os.path.join(args.saida_dir, "folha_previas.png")
    sheet.save(proof)
    print(f"folha de prova: {proof} {sheet.size}")


if __name__ == "__main__":
    main()
