#!/usr/bin/env python3
"""Redesenha em PT-BR os gráficos de interface editáveis (AT6P/SIR0).

Método: decodifica (10_at6p), apaga o texto original por interpolação
horizontal do fundo, desenha o texto novo no mesmo estilo (branco com
contorno preto; ciano no estado pressionado `_p`; cinza no desabilitado
`_d`), quantiza para a paleta original e recodifica em AT6P. Só a
região de pixels muda; paleta, células e resto do SIR0 ficam intactos.

Saída: build/texturas/<caminho relativo a extraido/> + folha de prova
build/texturas_folha.png. PNGs e texturas redesenhadas são LOCAIS
(fora do GitHub).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from importlib import import_module
at6p = import_module("10_at6p")

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "texturas"

WHITE, CYAN, GRAY, BLACK = (248, 248, 248), (0, 224, 224), (150, 150, 150), (8, 8, 8)


def nearest(palette, rgb):
    return min(range(1, 256),
               key=lambda i: sum((a - b) ** 2 for a, b in zip(palette[i], rgb)))


def erase(img, bbox):
    """Apaga o retângulo interpolando o fundo linha a linha."""
    x0, y0, x1, y1 = bbox
    pal, px, w = img.palette, img.pixels, img.w
    for y in range(y0, y1 + 1):
        left = pal[px[y * w + max(x0 - 1, 0)]]
        right = pal[px[y * w + min(x1 + 1, w - 1)]]
        for x in range(x0, x1 + 1):
            t = (x - x0 + 1) / (x1 - x0 + 2)
            rgb = tuple(round(a + (b - a) * t) for a, b in zip(left, right))
            px[y * w + x] = nearest(pal, rgb)


def fill(img, bbox, rgb):
    x0, y0, x1, y1 = bbox
    idx = nearest(img.palette, rgb)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            img.pixels[y * img.w + x] = idx


def draw_text(img, text, cx, cy, size, color, outline=BLACK, max_w=None):
    """Desenha texto centrado em (cx, cy), reduzindo a fonte se preciso."""
    while True:
        font = ImageFont.truetype(FONT, size * 4)
        mask = Image.new("L", (img.w * 4, img.h * 4), 0)
        d = ImageDraw.Draw(mask)
        box = d.textbbox((0, 0), text, font=font)
        tw, th = box[2] - box[0], box[3] - box[1]
        if max_w is None or tw // 4 <= max_w or size <= 6:
            break
        size -= 1
    d.text((cx * 4 - tw // 2 - box[0], cy * 4 - th // 2 - box[1]),
           text, font=font, fill=255)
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


def variant_color(name):
    if name.endswith("_p.dat"):
        return CYAN
    if name.endswith("_d.dat"):
        return GRAY
    return WHITE


# (arquivo, [(texto, bbox_apagar|None, cx, cy, tamanho, cor|None, contorno, larg_max)])
# cor None = pela variante (_p ciano, _d cinza, normal branco)
def btn160(text):
    return [(text, (16, 4, 143, 19), 80, 12, 13, None, BLACK, 124)]


def btn72(text):   # novel/room: ícone à esquerda
    return [(text, (27, 7, 67, 24), 48, 16, 13, None, BLACK, 38)]


def btn64(text):   # examines/return/search 64x32
    return [(text, (8, 8, 55, 25), 32, 17, 12, None, BLACK, 46)]


def btn64x48(text):  # item examines/return
    return [(text, (8, 10, 55, 43), 32, 30, 13, None, BLACK, 46)]


def save_btn():    # 64x32 "START save" -> "salvar"
    return [("salvar", (4, 6, 59, 26), 32, 16, 14, None, BLACK, 54)]


EDITS = {}
def add(group, names, make, *args):
    for n in names:
        EDITS[f"bg/minigame/{group}/resource/{n}"] = make(*args)

# Tela de título / início
for base, text in [("start", "Iniciar"), ("continue", "Continuar"),
                   ("erase", "Apagar dados"), ("escape", "Memórias da fuga"),
                   ("succeeds", "Começar com memórias"), ("yokoku", "Prévia")]:
    names = [f"{base}.dat", f"{base}_p.dat"]
    if base not in ("succeeds", "yokoku"):
        names.append(f"{base}_d.dat")
    add("start", names, btn160, text)
EDITS["bg/minigame/start/resource/bg_sub.dat"] = [
    ("Traduções: TheNobre", None, 128, 20, 12, WHITE, BLACK, 200)]  # topo: com save, 3 botoes cobriam o credito em cy=150
EDITS["bg/minigame/start/resource/bg_touch.dat"] = [
    ("pular >", (208, 172, 252, 188), 232, 180, 11, WHITE, BLACK, 44)]

# Barra de comandos (novel/room)
for group in ("novel", "room"):
    for base, text in [("calc", "calc."), ("file", "arq."), ("map", "mapa")]:
        add(group, [f"{base}.dat", f"{base}_d.dat", f"{base}_p.dat"], btn72, text)
    add(group, ["save.dat", "save_d.dat", "save_p.dat"], save_btn)
add("room", ["r_file.dat", "r_file_d.dat", "r_file_p.dat"],
    lambda: [("arq.", (2, 2, 36, 13), 19, 8, 10, None, BLACK, 34)])
add("room", ["saveicon.dat", "saveicon_p.dat"],
    lambda: [("salv. auto", (2, 2, 77, 13), 40, 8, 10, None, BLACK, 74)])

# Arquivos / fuga / itens
for group in ("file", "escape"):
    add(group, ["return.dat", "return_p.dat"] +
        (["return_d.dat"] if group == "file" else []), btn64, "Voltar")
add("file", ["examines.dat", "examines_d.dat", "examines_p.dat"], btn64, "Buscar")
add("item", ["examines.dat", "examines_d.dat", "examines_p.dat"], btn64x48, "Buscar")
add("item", ["return.dat", "return_d.dat", "return_p.dat"], btn64x48, "Voltar")
for base, text in [("action", "Combinando"), ("combine", "Combinar")]:
    add("item", [f"{base}.dat", f"{base}_d.dat", f"{base}_p.dat"],
        lambda t=text: [(t, (22, 3, 105, 27), 64, 16, 12, None, BLACK, 80)])
EDITS["bg/minigame/file/resource/new.dat"] = [
    (None, (0, 0, 39, 7), 0, 0, 0, (0, 160, 248), None, None),
    ("novo", None, 20, 4, 8, (32,32,32), None, 38)]
EDITS["bg/minigame/escape/resource/new.dat"] = [
    (None, (0, 2, 31, 13), 0, 0, 0, (248, 128, 0), None, None),
    ("novo", None, 16, 8, 9, WHITE, None, 30)]

# Mapa
for base, text in [("deck_a", "Convés A"), ("deck_b", "Convés B"),
                   ("deck_c", "Convés C"), ("deck_e", "Convés E")]:
    EDITS[f"bg/minigame/map/resource/{base}.dat"] = [
        (text, (0, 1, 47, 14), 24, 8, 10, WHITE, BLACK, 46)]
EDITS["bg/minigame/map/resource/deck_bottom.dat"] = [
    ("Convés inf.", (0, 1, 63, 14), 32, 8, 10, WHITE, BLACK, 62)]
add("map", ["search.dat", "search_p.dat"], btn64, "Voltar")
EDITS["bg/minigame/map/resource/bg_map_blank.dat"] = [
    ("Toque na área colorida da tela inferior", (8, 146, 247, 182),
     128, 155, 10, WHITE, None, 236),
    ("para ampliar o mapa da sala.", None, 128, 168, 10, WHITE, None, 236)]

# Prévia
for base, label, lines in [
        ("a", "Prévia A", ["Procure uma saída...",
                           "Procure uma porta com [9]."]),
        ("b", "Prévia B", ["Infelizmente,",
                           "essa é a resposta errada.",
                           "Na verdade... eu sou o Santa."])]:
    for suf in ("", "_s"):
        ops = [(lines[0], (6, 8, 97, 62), 52, 26, 9, WHITE, None, 92)]
        for i, line in enumerate(lines[1:], 1):
            ops.append((line, None, 52, 26 + i * 13, 9, WHITE, None, 92))
        ops.append((label, (6, 74, 97, 100), 52, 88, 11, WHITE, None, 92))
        EDITS[f"bg/minigame/preview/resource/{base}{suf}.dat"] = ops
add("preview", ["return.dat", "return_p.dat"], btn64, "Voltar")

# Calculadora
DARK = (16, 48, 96)
for name, text, bbox, cx, cy, size, maxw in [
        ("clear.dat", "LIMPAR", (2, 2, 61, 21), 32, 12, 12, 58),
        ("e_clear.dat", "LIMPAR", (2, 2, 85, 21), 44, 12, 13, 82),
        ("_hit1.dat", "RAIZ DIGITAL", (2, 2, 85, 21), 44, 12, 12, 82),
        ("suujikon_e.dat", "RAIZ DIGITAL", (2, 2, 85, 21), 44, 12, 12, 82),
        ("keisan.dat", "CÁLCULO", (2, 2, 61, 21), 32, 12, 12, 58),
        ("suujikon.dat", "RAIZ DIG.", (2, 2, 61, 21), 32, 12, 12, 58)]:
    EDITS[f"bg/minigame/calculator/resource/{name}"] = [
        (text, bbox, cx, cy, size, DARK, None, maxw)]
EDITS["bg/minigame/calculator/resource/e_error.dat"] = [
    (None, (136, 2, 231, 29), 0, 0, 0, (0, 0, 0), None, None),
    ("ERRO", None, 184, 16, 20, (0, 248, 0), None, 88)]
add("calculator", ["tansaku.dat", "tansaku_p.dat"], btn64, "Voltar")

# Tela de save: "save data" -> "dados salvos"
EDITS["bg/minigame/save/resource/bg_main.dat"] = [
    ("dados", (204, 156, 254, 170), 230, 163, 9, (216, 200, 120), None, 46),
    ("salvos", (204, 171, 254, 186), 230, 178, 9, (216, 200, 120), None, 46)]


def main():
    done = []
    for rel, ops in sorted(EDITS.items()):
        src = ROOT / "extraido" / rel
        img = at6p.load_image(src)
        orig_pixels = bytes(img.pixels)
        for text, bbox, cx, cy, size, color, outline, maxw in ops:
            if text is None:  # preenchimento sólido
                fill(img, bbox, color)
                continue
            if bbox:
                erase(img, bbox)
            draw_text(img, text, cx, cy, size,
                      color or variant_color(src.name), outline, maxw)
        out = at6p.save_image(img, src, OUT / rel)
        # prova de ida-e-volta: decodifica e confere pixels e o resto
        back = at6p.load_image(OUT / rel)
        assert bytes(back.pixels) == bytes(img.pixels), rel
        assert back.palette == img.palette and back.cells == img.cells, rel
        assert bytes(img.pixels) != orig_pixels, rel
        done.append((rel, len(src.read_bytes()), len(out)))
    print(f"{len(done)} gráficos redesenhados em build/texturas/")
    for rel, a, b in done:
        print(f"  {rel}: {a} -> {b} bytes")
    # folha de prova
    thumbs = []
    for rel, _, _ in done:
        im = at6p.load_image(OUT / rel)
        from PIL import Image as PILImage
        t = PILImage.new("RGBA", (im.w, im.h), (30, 30, 45, 255))
        for i, px in enumerate(im.pixels):
            if px:
                t.putpixel((i % im.w, i // im.w), im.palette[px] + (255,))
        thumbs.append((rel.split("/")[-2] + "/" + rel.split("/")[-1], t))
    W = 460
    H = sum(t.height + 14 for _, t in thumbs)
    sheet = Image.new("RGB", (W, H), (18, 18, 28))
    d = ImageDraw.Draw(sheet)
    y = 0
    for name, t in thumbs:
        sheet.paste(t, (190, y), t)
        d.text((2, y + 2), name, fill=(255, 255, 0))
        y += t.height + 14
    sheet.save(ROOT / "build" / "texturas_folha.png")
    print("folha de prova: build/texturas_folha.png", sheet.size)


if __name__ == "__main__":
    main()
