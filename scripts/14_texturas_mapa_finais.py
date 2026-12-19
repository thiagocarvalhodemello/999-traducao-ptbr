#!/usr/bin/env python3
"""Redesenha em PT-BR mapa/finais (frente 14), método do 11_texturas.py.

Inventário (inspeção visual em build/inventario_mapa/):
- bg/minigame/map: os 22 arquivos de sala em deck_*/resource/ são
  máscaras brancas de destaque (uma só cor, sem texto) e
  deck/deck_btm_{ginásio,enfermaria} são overlays de destaque sem
  texto; as plantas dos conveses (840x96), bg_sub e panel não têm
  texto. Os nomes de sala do mapa são texto (arm9/etc/room, já
  traduzidos), não gráfico. Nada a redesenhar aqui.
- bg/topview (45): vistas de cima das salas, sem nenhum rótulo.
- bg/novel/staff_000..021 (22): ilustrações dos créditos, sem texto
  (o texto dos créditos é etc/staff, já traduzido).
- bg/novel/end_010/020, white_010, youfoundit: ilustração/tela lisa.
- Com texto e redesenhados aqui: endtelop_010..040, seek_a_way_out
  00/01, file_esc_a31_0 (Ship's Log), file_esc_a42_2 (cross puzzle),
  file_esc_b32_0 (Pushmaster) e file_blank (texto em japonês).
- Mantidos de propósito: file_esc_a21_0 (John/Lucy, kg, números),
  a31_1 (STOP/DEAD/HALF/FULL/SLOW: literal de puzzle, como no
  dicionário), a32_1/2/3 e a42_1_* (números/Morse/sequências),
  a42_2 "Base +a?" (igual em PT), logos (Chunsoft/Aksys/etc.) e os
  demais file_esc sem escrita.

Saída: build/texturas/<caminho relativo a extraido/> + folha
build/texturas_mapa_finais_folha.png (antes/depois). Locais, fora
do GitHub.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from importlib import import_module
at6p = import_module("10_at6p")

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "texturas"
F = "/usr/share/fonts/truetype/"
SANS_B = F + "liberation/LiberationSans-Bold.ttf"
SANS_BI = F + "liberation/LiberationSans-BoldItalic.ttf"
SERIF_B = F + "liberation/LiberationSerif-Bold.ttf"
COND_B = F + "noto/NotoSans-CondensedBold.ttf"
COND = F + "noto/NotoSans-Condensed.ttf"

WHITE, BLACK = (248, 248, 248), (8, 8, 8)


def nearest(palette, rgb):
    return min(range(1, 256),
               key=lambda i: sum((a - b) ** 2 for a, b in zip(palette[i], rgb)))


def erase(img, bbox):
    """Apaga o retângulo interpolando o fundo linha a linha (11)."""
    x0, y0, x1, y1 = bbox
    pal, px, w = img.palette, img.pixels, img.w
    for y in range(y0, y1 + 1):
        left = pal[px[y * w + max(x0 - 1, 0)]]
        right = pal[px[y * w + min(x1 + 1, w - 1)]]
        for x in range(x0, x1 + 1):
            t = (x - x0 + 1) / (x1 - x0 + 2)
            rgb = tuple(round(a + (b - a) * t) for a, b in zip(left, right))
            px[y * w + x] = nearest(pal, rgb)


def text_mask(img, text, font_path, size, max_w=None):
    """Máscara 4x do texto, reduzindo a fonte até caber em max_w."""
    while True:
        font = ImageFont.truetype(font_path, size * 4)
        mask = Image.new("L", (img.w * 4, img.h * 4), 0)
        d = ImageDraw.Draw(mask)
        box = d.textbbox((0, 0), text, font=font)
        tw, th = box[2] - box[0], box[3] - box[1]
        if max_w is None or tw // 4 <= max_w or size <= 6:
            return mask, box, tw, th, size
        size -= 1


def paint_mask(img, mask, color, outline=None):
    small = mask.resize((img.w, img.h), Image.LANCZOS)
    pts = {(x, y) for y in range(img.h) for x in range(img.w)
           if small.getpixel((x, y)) > 110}
    if outline is not None:
        oidx = nearest(img.palette, outline)
        for x, y in pts:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < img.w and 0 <= ny < img.h and (nx, ny) not in pts:
                        img.pixels[ny * img.w + nx] = oidx
    fidx = nearest(img.palette, color)
    for x, y in pts:
        img.pixels[y * img.w + x] = fidx


def draw_text(img, text, cx, cy, size, color, outline=None, max_w=None,
              font_path=SANS_B, align="center"):
    """Texto centrado em (cx, cy); align right/left usa cx como borda."""
    _, _, _, _, size = text_mask(img, text, font_path, size, max_w)
    font = ImageFont.truetype(font_path, size * 4)
    mask = Image.new("L", (img.w * 4, img.h * 4), 0)
    d = ImageDraw.Draw(mask)
    box = d.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    if align == "right":
        x = cx * 4 - tw - box[0]
    elif align == "left":
        x = cx * 4 - box[0]
    else:
        x = cx * 4 - tw // 2 - box[0]
    d.text((x, cy * 4 - th // 2 - box[1]), text, font=font, fill=255)
    paint_mask(img, mask, color, outline)


def fill(img, bbox, rgb):
    x0, y0, x1, y1 = bbox
    idx = nearest(img.palette, rgb)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            img.pixels[y * img.w + x] = idx


def clone(img, bbox, dy, factor=1.0):
    """Copia a textura de dy pixels acima sobre o retângulo."""
    x0, y0, x1, y1 = bbox
    src = bytes(img.pixels)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            b = src[(y + dy) * img.w + x]
            if factor != 1.0 and b:
                rgb = tuple(round(c * factor) for c in img.palette[b])
                b = nearest(img.palette, rgb)
            img.pixels[y * img.w + x] = b


def polygon_fill(img, poly, top, bottom, border):
    """Preenche polígono com degradê vertical + borda, quantizando."""
    layer = Image.new("RGB", (img.w, img.h), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    ys = [p[1] for p in poly]
    for y in range(min(ys), max(ys) + 1):
        t = (y - min(ys)) / max(1, max(ys) - min(ys))
        rgb = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom))
        d.line([(0, y), (img.w, y)], fill=rgb)
    mask = Image.new("L", (img.w, img.h), 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    for y in range(img.h):
        for x in range(img.w):
            if mask.getpixel((x, y)):
                img.pixels[y * img.w + x] = nearest(img.palette,
                                                    layer.getpixel((x, y)))
    edge = Image.new("L", (img.w * 4, img.h * 4), 0)
    ImageDraw.Draw(edge).polygon([(x * 4, y * 4) for x, y in poly],
                                 outline=255, width=4)
    paint_mask(img, edge, border)


def draw_rotated(img, lines, cx, cy, size, color, angle, font_path):
    """Linhas centradas, giradas de `angle` graus (positivo = desce p/ direita)."""
    font = ImageFont.truetype(font_path, size * 4)
    mask = Image.new("L", (img.w * 4, img.h * 4), 0)
    d = ImageDraw.Draw(mask)
    lh = size * 4 + 4
    y = cy * 4 - lh * len(lines) // 2
    for line in lines:
        box = d.textbbox((0, 0), line, font=font)
        d.text((cx * 4 - (box[2] - box[0]) // 2 - box[0], y - box[1]),
               line, font=font, fill=255)
        y += lh
    mask = mask.rotate(-angle, center=(cx * 4, cy * 4), resample=Image.BILINEAR)
    paint_mask(img, mask, color)


# --- edições -------------------------------------------------------------
def edit_endtelop(img, text):
    erase(img, (60, 150, 250, 178))
    draw_text(img, text, 244, 164, 20, WHITE, None, 200, SERIF_B, "right")


def edit_seek(img, color, outline, top):
    # apaga só o texto; o sublinhado original fica
    for y in range(0, top):
        for x in range(img.w):
            img.pixels[y * img.w + x] = 0
    draw_text(img, "Procure uma saída!", img.w // 2, top // 2 + 1, 32,
              color, outline, img.w - 8, SANS_BI)


def edit_shiplog(img):
    poly = [(104, 51), (157, 56), (166, 74), (112, 83), (100, 67)]
    polygon_fill(img, poly, (200, 176, 110), (150, 124, 72), (96, 76, 40))
    draw_rotated(img, ["Diário", "de Bordo"], 132, 66, 11,
                 (48, 36, 16), 6, SERIF_B)


def edit_cross(img):
    dark = (24, 24, 24)
    erase(img, (2, 2, 253, 18))
    draw_text(img, "Quebra-cabeça de cruz de 9 painéis - Primeira versão",
              4, 10, 12, dark, None, 250, COND_B, "left")
    erase(img, (2, 145, 253, 191))
    draw_text(img, "1. Some os números alinhados", 4, 154, 11, dark,
              None, 248, COND_B, "left")
    draw_text(img, "na horizontal e na vertical.", 16, 166, 11, dark,
              None, 236, COND_B, "left")
    draw_text(img, "2. Não calcule as áreas coloridas.", 4, 183, 11, dark,
              None, 248, COND_B, "left")
    # "Base +a?" mantido: igual em PT


def edit_push(img):
    dark = (40, 36, 32)
    erase(img, (104, 0, 253, 84))
    lines = ["• Você pode se mover em", "quatro direções. Não pode",
             "se mover na diagonal.",
             "• Se os movimentos do", "Pushmaster 5000 passarem",
             "da bateria, ele reinicia."]
    for i, line in enumerate(lines):
        cy = 8 + i * 12 + (5 if i >= 3 else 0)
        draw_text(img, line, 108, cy, 11, dark, None, 145, COND_B, "left")
    erase(img, (8, 104, 100, 134))
    draw_text(img, '"Não levanta', 14, 113, 11, (232, 32, 24),
              None, 86, COND_B, "left")
    draw_text(img, 'objetos pesados."', 14, 125, 11, (232, 32, 24),
              None, 86, COND_B, "left")
    fill(img, (98, 138, 253, 190), (192, 184, 152))
    for i, (a, b) in enumerate([("Reiniciar", "Refazer comando"),
                                ("Voltar", "Sair do comando"),
                                ("Alavanca", "Iniciar comando")]):
        cy = 146 + i * 17
        draw_text(img, a, 100, cy, 10, dark, None, 46, COND_B, "left")
        draw_text(img, b, 150, cy, 10, dark, None, 102, COND_B, "left")


def edit_blank(img):
    clone(img, (6, 153, 248, 185), -64, 0.5)
    draw_text(img, "Você ainda não obteve este arquivo.", 10, 167, 12,
              WHITE, BLACK, 232, SANS_B, "left")


EDITS = {
    "bg/novel/endtelop_010.dat": lambda i: edit_endtelop(i, "FIM"),
    "bg/novel/endtelop_020.dat": lambda i: edit_endtelop(i, "FINAL RUIM"),
    "bg/novel/endtelop_030.dat": lambda i: edit_endtelop(i, "Continua..."),
    "bg/novel/endtelop_040.dat": lambda i: edit_endtelop(i, "O fim... ou será?"),
    "bg/sprite/seek_a_way_out_00.dat": lambda i: edit_seek(i, BLACK, None, 37),
    "bg/sprite/seek_a_way_out_01.dat": lambda i: edit_seek(i, (224, 224, 224), BLACK, 35),
    "bg/novel/file_esc_a31_0.dat": edit_shiplog,
    "bg/novel/file_esc_a42_2.dat": edit_cross,
    "bg/novel/file_esc_b32_0.dat": edit_push,
    "bg/novel/file_blank.dat": edit_blank,
}


def render(img, bg=(30, 30, 45)):
    t = Image.new("RGBA", (img.w, img.h), bg + (255,))
    t.putdata([img.palette[b] + (255,) if b else bg + (255,)
               for b in img.pixels])
    return t


def main():
    done = []
    for rel, fn in sorted(EDITS.items()):
        src = ROOT / "extraido" / rel
        img = at6p.load_image(src)
        orig = at6p.load_image(src)
        orig_dec = at6p.decode(src.read_bytes())
        fn(img)
        out = at6p.save_image(img, src, OUT / rel)
        # prova: ida-e-volta = pixels/paleta/células do editado e
        # resto do SIR0 (fora da região de pixels) byte a byte igual
        back = at6p.load_image(OUT / rel)
        assert bytes(back.pixels) == bytes(img.pixels), rel
        assert back.palette == img.palette and back.cells == img.cells, rel
        new_dec = at6p.decode((OUT / rel).read_bytes())
        a, b = bytearray(orig_dec), bytearray(new_dec)
        lo, hi = img.pix_off, img.pix_off + len(img.pixels)
        assert len(a) == len(b) and a[:lo] == b[:lo] and a[hi:] == b[hi:], rel
        assert bytes(img.pixels) != bytes(orig.pixels), rel
        done.append((rel, orig, back, len(src.read_bytes()), len(out)))
        print(f"  {rel}: {len(src.read_bytes())} -> {len(out)} bytes")
    print(f"{len(done)} gráficos redesenhados em build/texturas/")
    # folha de prova antes/depois
    rows = []
    for rel, orig, back, _, _ in done:
        rows.append((rel + "  ANTES", render(orig)))
        rows.append((rel + "  DEPOIS", render(back)))
    W = 820
    H = sum(t.height + 16 for _, t in rows)
    sheet = Image.new("RGB", (W, H), (18, 18, 28))
    d = ImageDraw.Draw(sheet)
    y = 0
    for name, t in rows:
        d.text((2, y + 2), name, fill=(255, 255, 0))
        sheet.paste(t, (260, y), t)
        y += t.height + 16
    sheet.save(ROOT / "build" / "texturas_mapa_finais_folha.png")
    print("folha de prova: build/texturas_mapa_finais_folha.png", sheet.size)


if __name__ == "__main__":
    main()
