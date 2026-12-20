#!/usr/bin/env python3
"""Legenda PT-BR do vídeo de abertura do 999 (DS): opening_demo_010.mods.

Padrão de estilo do Thiago (v3, vale p/ os 5 vídeos): legenda clássica fixa
na base inferior, centrada, amarelo queimado #FFBE00 com contorno preto ~1px,
SEM tarja/caixa atrás. Frame 256x192: Liberation Sans Bold 18px,
centrada (cx=128), baseline da última linha em y=178
(14px da borda inferior), linhas de 20px crescendo para cima, máx. 2 linhas.

Método:
  1. Decodifica os 1080 frames (256x192, 15fps, sem áudio) com o ffmpeg do
     sistema e converte os planos YCgCo do Mobiclip para RGB (mesma rota do
     subtitle_movie.py do Avalon Code).
  2. Timing de cada bloco medido frame a frame nos frames originais
     (tipografia cinética: texto gigante rolando/girando sobre a arte).
  3. Apaga o texto EN por inpainting da máscara blackhat/tophat (+ máscara
     vermelha onde o texto é avermelhado) restrita à região de cada bloco.
     Onde a limpeza borra a arte mas apaga o EN, prevalece apagar; resíduos
     fracos em frames de flash/transição são registrados no relatório.
  4. Queima a legenda PT-BR fixa na base, com fade acompanhando cada bloco.
     Mantidos do original: "Nonary Game" e "Ganzfeld" (glossário), fórmula
     química C3H5(OH)3/HO/OH, nomes-fantasma JUNPEI/AKANE ao fundo, colunas
     e fotos do jornal (ilegíveis) e números das portas. Painel RED
     "VACANT" redesenhado como "LIVRE" no próprio painel.
  5. Re-codifica com o mobipeg (-mobiclip 2 -moflex 0, tabelas DS; moflex=1
     trava no player do DS), qp 18, mesmos fps/dimensões/contagem.
  6. Valida decodificando de volta e gera a folha de prova antes/depois.

Uso (a partir da raiz do projeto, com o venv que tem opencv):
  ~/workspace/avalon-code-revisao/.venv/bin/python scripts/21_video_abertura.py
  ... --preview /tmp/previa.png   # só folha de prova, sem codificar
Requer: ffmpeg no PATH, mobipeg (MOBIPEG_FFMPEG ou caminho padrão abaixo),
numpy, Pillow, opencv-python-headless.
"""
from __future__ import annotations
import argparse, os, subprocess, tempfile
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 256, 192, 15
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOBIPEG = os.environ.get(
    "MOBIPEG_FFMPEG",
    os.path.expanduser("~/workspace/avalon-code-revisao/tools_local/mobipeg/ffmpeg"))
FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
YELLOW = (255, 190, 0)  # #FFBE00          # amarelo queimado forte
OUTLINE = (0, 0, 0)
BASELINE = 178                  # baseline da última linha (14px da borda)
LINE_H = 20
FONT_SIZE = 18
SS = 3                          # supersampling do desenho da legenda

# ---------------------------------------------------------------- cor YCgCo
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
                        "-i", path, "-c:v", "rawvideo", "-pix_fmt", "yuv420p", tmp],
                       check=True)
        return planes_to_rgb(open(tmp, "rb").read())
    finally:
        os.unlink(tmp)

def encode(frames: np.ndarray, out_path: str, qp: int) -> None:
    if not os.path.exists(MOBIPEG):
        raise SystemExit(f"mobipeg não encontrado em {MOBIPEG} (defina MOBIPEG_FFMPEG)")
    data = b"".join(rgb_to_planes(f) for f in frames)
    # -mobiclip 2 -moflex 0: tabelas MODS (DS). moflex=1 (Wii/3DS) trava no DS.
    p = subprocess.Popen([MOBIPEG, "-hide_banner", "-loglevel", "error", "-y",
                          "-f", "rawvideo", "-pix_fmt", "yuv420p",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-an", "-c:v", "mobiclip", "-mobiclip", "2",
                          "-moflex", "0", "-qp", str(qp), out_path],
                         stdin=subprocess.PIPE)
    p.communicate(data)
    if p.returncode != 0:
        raise SystemExit(f"mobipeg falhou (código {p.returncode})")

# ---------------------------------------------------------------- limpeza EN
def clean(frame, roi, kind="white", thresh=35, dil=3, k=9, red=False):
    """Inpainting da máscara de texto (blackhat p/ texto escuro, tophat p/
    texto claro) restrita à ROI (x0,y0,x1,y1). red=True soma pixels
    avermelhados (texto vermelho/rosa sobre fundo escuro)."""
    x0, y0, x1, y1 = roi
    gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
    kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    resp = cv2.morphologyEx(
        gray, cv2.MORPH_BLACKHAT if kind == "black" else cv2.MORPH_TOPHAT, kern)
    mask = np.zeros(gray.shape, np.uint8)
    sub = resp[y0:y1, x0:x1] > thresh
    if red:
        r = frame[y0:y1, x0:x1, 0].astype(int)
        g = frame[y0:y1, x0:x1, 1].astype(int)
        sub |= (r > g + 26) & (r > 58)
    mask[y0:y1, x0:x1] = sub.astype(np.uint8)
    if mask.sum() == 0:
        return frame
    mask = cv2.dilate(mask, np.ones((dil, dil), np.uint8))
    return cv2.inpaint(frame, mask, 3, cv2.INPAINT_TELEA)

# ---------------------------------------------------------------- legenda
_font_cache = {}
def _font(size):
    if size not in _font_cache:
        _font_cache[size] = ImageFont.truetype(FONT, size * SS)
    return _font_cache[size]

def _line_width(text, size):
    """Largura em px finais; os colchetes 【】 não têm glifo na fonte e são
    desenhados à mão com largura 0.42*size cada."""
    f = _font(size)
    return sum(0.42 * size if ch in "【】" else f.getlength(ch) / SS
               for ch in text)

def _draw_line(d, text, cx, baseline, size, alpha):
    f = _font(size)
    x = (cx - _line_width(text, size) / 2) * SS
    y = baseline * SS
    fill = YELLOW + (int(255 * alpha),)
    stroke = OUTLINE + (int(255 * alpha),)
    sw = SS  # contorno ~1px no frame final
    for ch in text:
        if ch in "【】":
            bw = 0.42 * size * SS
            top, bot = y - 0.78 * size * SS, y + 0.06 * size * SS
            tick = 0.30 * size * SS
            vx = x + (0.10 * size * SS if ch == "【" else bw - 0.10 * size * SS)
            x0 = vx if ch == "【" else vx - tick
            x1 = vx + tick if ch == "【" else vx
            for color, wdt in ((stroke, sw + 3), (fill, sw)):
                d.line([(vx, top), (vx, bot)], fill=color, width=wdt)
                d.line([(x0, top), (x1, top)], fill=color, width=wdt)
                d.line([(x0, bot), (x1, bot)], fill=color, width=wdt)
            x += bw
        else:
            d.text((x, y), ch, font=f, fill=fill, anchor="ls",
                   stroke_width=sw, stroke_fill=stroke)
            x += f.getlength(ch)

def subtitle(frame, lines, alpha=1.0, size=FONT_SIZE):
    """Legenda fixa na base: centrada, baseline da última linha em y=178."""
    if alpha <= 0 or not lines:
        return frame
    while size > 14 and max(_line_width(l, size) for l in lines) > W - 8:
        size -= 1
    layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for j, line in enumerate(lines):
        baseline = BASELINE - (len(lines) - 1 - j) * LINE_H
        _draw_line(d, line, W / 2, baseline, size, alpha)
    base = Image.fromarray(frame).convert("RGBA")
    base.alpha_composite(layer.resize((W, H), Image.LANCZOS))
    return np.asarray(base.convert("RGB"))

def ramp(i, a, b):
    return min(1.0, max(0.0, (i - a) / max(1, b - a)))

def inout(i, a_in, b_in, a_out, b_out):
    return ramp(i, a_in, b_in) * (1.0 - ramp(i, a_out, b_out))

# ---------------------------------------------------------------- blocos
# Timings medidos nos frames (15fps). Cada função limpa o EN do seu bloco e
# queima a legenda PT-BR na base. Sobreposições chamam dois blocos no frame.
def blk_intro(fr, i):
    # 0-261: fundo preto puro, só o texto EN. Apaga tudo (preto) e legenda.
    fr = np.zeros_like(fr)
    if 14 <= i <= 64:        # "Why do I..." (blur de saída 53-64)
        fr = subtitle(fr, ["Por que eu..."], inout(i, 14, 24, 54, 64))
    elif 65 <= i <= 119:     # "know?" (blur 106-119)
        fr = subtitle(fr, ["sei?"], inout(i, 66, 76, 108, 118))
    elif 120 <= i <= 150:    # "Why..."
        fr = subtitle(fr, ["Por que..."], ramp(i, 120, 129))
    elif 151 <= i <= 203:    # "Why... / Why do I know..." (blur 188-203)
        fr = subtitle(fr, ["Por que...", "Por que eu sei..."],
                      inout(i, 151, 158, 190, 202))
    elif 210 <= i <= 261:    # "these things?" avermelhado, letras espalham
        fr = subtitle(fr, ["dessas coisas?"], inout(i, 212, 235, 256, 262))
    return fr

def blk_where(fr, i):
    # 262-334: "Where am I..." pequeno + "What the hell happened...?"
    # gigante vertical à direita, sobre Junpei/June. Limpa os dois.
    fr = clean(fr, (0, 68, 185, 108), "white", 24, 3, 9)
    fr = clean(fr, (150, 0, 256, 192), "white", 24, 3, 11)
    a = inout(i, 264, 276, 312, 326)
    return subtitle(fr, ["Onde estou...", "Que diabos aconteceu...?"], a)

def blk_chosen(fr, i):
    # 348-364: "You have been chosen" diagonal sobre braço/fundo preto.
    fr = clean(fr, (0, 0, 256, 192), "white", 45, 3, 9)
    return subtitle(fr, ["Você foi escolhido"], inout(i, 348, 354, 360, 365))

def blk_ice(fr, i):
    # 366-386: "Ice-9" gigante + definição, sobre gelo claro (texto escuro).
    fr = clean(fr, (0, 22, 256, 192), "black", 18, 5, 13)
    a = inout(i, 367, 374, 384, 387)
    return subtitle(fr, ["Gelo-9 — não derrete",
                         "até 96 graus Fahrenheit."], a)

def blk_glycerin(fr, i):
    # 387-410: pergunta sobre a molécula. Fórmula (topo/HO/OH) preservada:
    # limpeza só na faixa do texto.
    fr = clean(fr, (0, 48, 256, 132), "white", 22, 3, 7)
    fr = clean(fr, (0, 48, 256, 132), "black", 25, 3, 7)
    a = inout(i, 388, 396, 405, 411)
    return subtitle(fr, ["Você já ouviu a história da",
                         "cristalização da glicerina?"], a)

def blk_victims_news(fr, i):
    # 411-462: "Over 1,500 victims" diagonal sobre navio e depois sobre o
    # jornal "MISSING! Where have these 16 boys and girls disappeared".
    fr = clean(fr, (0, 0, 256, 50), "black", 30, 3, 7)       # manchete
    fr = clean(fr, (0, 0, 256, 192), "white", 28, 5, 7)     # victims
    if i <= 435:
        return subtitle(fr, ["Mais de 1.500 vítimas"],
                        inout(i, 412, 418, 432, 436))
    # manchete longa: 3 linhas (único bloco assim) p/ manter os 18px
    return subtitle(fr, ["DESAPARECIDOS!", "Para onde foram os 16",
                         "meninos e meninas?"],
                    inout(i, 436, 440, 456, 463))

def blk_telepathic(fr, i):
    # 445-515: "Telepathic Mechanism Hypothesis" gigante rolando; "Ganzfeld"
    # embaixo (mantido, glossário) fica fora da ROI de limpeza.
    fr = clean(fr, (0, 46, 256, 110), "white", 27, 3, 11)
    a = inout(i, 448, 458, 502, 514)
    return subtitle(fr, ["Hipótese do Mecanismo",
                         "Telepático — Ganzfeld"], a)

def blk_god_devil(fr, i):
    # 500-578: "Is this about God...?" vertical à direita; "Or maybe it's
    # about the Devil..." horizontal (Devil em vermelho).
    fr = clean(fr, (182, 0, 256, 192), "white", 16, 7, 15)
    fr = clean(fr, (182, 0, 256, 192), "black", 25, 3, 9)
    fr = clean(fr, (0, 76, 256, 114), "black", 28, 3, 9, red=True)
    if i < 536:
        return subtitle(fr, ["Isso é sobre Deus...?"],
                        inout(i, 502, 512, 532, 536))
    return subtitle(fr, ["Ou talvez seja sobre", "o Diabo..."],
                    inout(i, 536, 542, 570, 579))

def blk_zero(fr, i):
    # 605-695: "I am 【Zero】." sobre máscara/personagens (texto escuro).
    fr = clean(fr, (0, 108, 225, 152), "black", 34, 3, 9)
    return subtitle(fr, ["Eu sou 【Zero】."], inout(i, 606, 613, 688, 696))

def blk_seek(fr, i):
    # 688-767: "Seek a way out..." gigante vertical; painel RED "VACANT"
    # (731-767) redesenhado como "LIVRE" no painel.
    fr = clean(fr, (105, 0, 256, 192), "black", 34, 3, 11)
    if 731 <= i <= 767:
        fr = clean(fr, (98, 16, 174, 44), "black", 22, 3, 7)
        layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        _draw_line(ImageDraw.Draw(layer), "LIVRE", 136, 37, 13, 1.0)
        base = Image.fromarray(fr).convert("RGBA")
        base.alpha_composite(layer.resize((W, H), Image.LANCZOS))
        fr = np.asarray(base.convert("RGB"))
    return subtitle(fr, ["Procure uma saída..."], inout(i, 690, 698, 758, 768))

def blk_door(fr, i):
    # 771-852: "Seek a door that carries a 【9】." sobre montagem de portas.
    fr = clean(fr, (0, 86, 256, 116), "black", 20, 5, 9)
    a = inout(i, 772, 780, 842, 853)
    return subtitle(fr, ["Procure uma porta que", "tenha um 【9】."], a)

def blk_hours(fr, i):
    # 853-946: "【9 hours】. That is the time you will be given to make your
    # escape." avermelhado sobre o 9 de sangue e depois o grupo.
    fr = clean(fr, (0, 80, 256, 126), "white", 16, 5, 9, red=True)
    a = inout(i, 856, 866, 932, 946)
    return subtitle(fr, ["【9 horas】. Esse é o tempo",
                         "que você terá para escapar."], a)

def blk_now(fr, i):
    # 970-1072: "Now, it is time. / Let our game begin." sobre fumaça azul;
    # saída em blur+escurecimento (1053-1072), como no original.
    lines = ["Agora, chegou a hora.", "Que o nosso jogo comece."]
    if i <= 1052:
        fr = clean(fr, (30, 76, 230, 140), "white", 36, 3, 7)
        a = ramp(i, 972, 983)
        if i < 1002:
            return subtitle(fr, lines[:1], a)
        if i < 1012:         # 2ª linha entra com fade próprio
            layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            _draw_line(d, lines[0], W / 2, BASELINE - LINE_H, FONT_SIZE, a)
            _draw_line(d, lines[1], W / 2, BASELINE, FONT_SIZE,
                       ramp(i, 1002, 1012))
            base = Image.fromarray(fr).convert("RGBA")
            base.alpha_composite(layer.resize((W, H), Image.LANCZOS))
            return np.asarray(base.convert("RGB"))
        return subtitle(fr, lines, a)
    fr = clean(fr, (30, 76, 230, 140), "white", 30, 5, 9)
    p = ramp(i, 1053, 1072)
    fr = subtitle(fr, lines, 1.0 - p)
    img = Image.fromarray(fr).filter(ImageFilter.GaussianBlur(1 + 5 * p))
    return np.clip(np.asarray(img).astype(np.float32) * (1 - 0.85 * p),
                   0, 255).astype(np.uint8)

BLOCKS = [
    (0, 261, blk_intro),
    (262, 334, blk_where),
    (346, 365, blk_chosen),
    (366, 387, blk_ice),
    (387, 411, blk_glycerin),
    (411, 463, blk_victims_news),
    (445, 515, blk_telepathic),
    (500, 579, blk_god_devil),
    (605, 696, blk_zero),
    (688, 768, blk_seek),
    (771, 853, blk_door),
    (853, 947, blk_hours),
    (970, 1079, blk_now),
]
# 579-604 "Nonary Game" mantido (glossário): frames intocados.
# 335-345 "9" de partículas e 948-969 fumaça sem texto: intocados.

def process(frames: np.ndarray) -> np.ndarray:
    out = frames.copy()
    for i in range(len(frames)):
        fr = out[i]
        for a, b, fn in BLOCKS:
            if a <= i <= b:
                fr = fn(fr, i)
        out[i] = fr
    return out

# folha de prova: (frame, rótulo) representativo de cada bloco
PROOF = [
    (30, "Por que eu..."), (85, "sei?"), (170, "Por que eu sei..."),
    (240, "dessas coisas?"), (285, "Onde estou/Que diabos"),
    (355, "Você foi escolhido"), (378, "Gelo-9"), (400, "glicerina"),
    (420, "1.500 vítimas"), (445, "DESAPARECIDOS"), (485, "Hipótese/Ganzfeld"),
    (545, "Deus/Diabo"), (600, "Nonary Game (mantido)"), (640, "Eu sou Zero"),
    (735, "Procure uma saída/LIVRE"), (766, "LIVRE (painel)"),
    (825, "porta 9"), (900, "9 horas"), (1030, "Agora/Que o jogo comece"),
]

def proof_sheet(before, after, path):
    cols, sc = 4, 2
    rows = (len(PROOF) + cols - 1) // cols
    cw, ch = W * sc, H * sc + 16
    sheet = Image.new("RGB", (cols * cw, rows * 2 * ch), (35, 35, 35))
    d = ImageDraw.Draw(sheet)
    for k, (fi, label) in enumerate(PROOF):
        x = (k % cols) * cw
        y = (k // cols) * 2 * ch
        for j, src in enumerate((before, after)):
            yy = y + j * ch
            sheet.paste(Image.fromarray(src[fi]).resize((W * sc, H * sc),
                                                        Image.NEAREST),
                        (x, yy + 16))
            d.text((x + 4, yy + 3),
                   f"f{fi} {'antes' if j == 0 else 'depois'} — {label}",
                   fill=(255, 255, 0))
    sheet.save(path)
    return path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", default=os.path.join(
        ROOT, "extraido/movie/opening_demo_010.mods"))
    ap.add_argument("--saida", default=os.path.join(
        ROOT, "build/videos_v3/opening_demo_010.mods"))
    ap.add_argument("--folha", default=os.path.join(
        ROOT, "build/videos_v3/folha_abertura.png"))
    ap.add_argument("--qp", type=int, default=18)
    ap.add_argument("--preview", help="só gera folha de prova neste PNG")
    args = ap.parse_args()

    frames = decode(args.entrada)
    print(f"{args.entrada}: {len(frames)} frames {W}x{H}@{FPS}, "
          f"{os.path.getsize(args.entrada)} bytes")
    out = process(frames)
    if args.preview:
        proof_sheet(frames, out, args.preview)
        print(f"prévia em {args.preview}")
        return
    os.makedirs(os.path.dirname(args.saida), exist_ok=True)
    encode(out, args.saida, args.qp)
    print(f"gerado {args.saida} ({os.path.getsize(args.saida)} bytes, "
          f"qp={args.qp})")
    back = decode(args.saida)
    assert back.shape == frames.shape, \
        f"estrutura divergiu: {back.shape} vs {frames.shape}"
    diff = np.abs(back.astype(int) - out.astype(int)).mean()
    print(f"validação: {len(back)} frames {W}x{H}@{FPS} de volta; "
          f"erro médio de re-codificação {diff:.2f}/255")
    proof_sheet(frames, back, args.folha)
    print(f"folha de prova em {args.folha}")

if __name__ == "__main__":
    main()
