#!/usr/bin/env python3
"""Redesenha em PT-BR as mensagens gráficas dos 32 puzzles (bg/minigame/*).

Inventário (2026-12-18, folhas em build/inventario_puzzles/): os 745 .dat
das 32 pastas de puzzle foram conferidos visualmente. Texto de interface
traduzível: Back/Reset (icon_quit/reset), ERROR e frases de erro, a faixa
de falha do lightsout, Spin roulette, On/Off e ON/OFF, STOP do leme,
Moves e o manual do Pushmaster (bg_torisetu).

Ficam em inglês (literais citados no texto traduzido / lógica do puzzle,
docs/GLOSSARIO.md): LOCK/OPEN (incl. LOCK-OPEN, KEY LOCK OPEN!, cardok/
doorok, bg_sub/bg_lock), FULL/HALF/SLOW/DEAD SLOW/STOP do telégrafo
(display_* e o disco bg_telegraph; sequências FULL->HALF->SLOW e
HALF->DEAD->STOP no texto), Check (botao DCheckD no texto), Enter/Clr e
C/E (teclas citadas: E=Enter, C=Clear, CLEAR), OK, letras/numeros de
teclado, cartas, paineis e lombadas, A~I/J~R/S~Z do Morse, bussola,
kg, XIII/XIV, ASTRONOMY das lombadas (cenario).

Método igual ao 11_texturas.py: apaga por interpolação/preenchimento,
desenha no mesmo estilo/cor, quantiza para a paleta original, recodifica
AT6P. Só pixels mudam; paleta, células e resto do SIR0 intactos (provado
por ida-e-volta em cada arquivo). O icon_reset do a51_anagram é gravado
espelhado (como os $pnl_* da pasta; o jogo espelha de volta), então é
editado espelhado e regravado espelhado.

Saída: build/texturas/<caminho relativo a extraido/> (local, fora do
GitHub) + folha de prova build/texturas_puzzles_folha.png.
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from importlib import import_module
at6p = import_module("10_at6p")

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "texturas"
MINI = ROOT / "extraido" / "bg" / "minigame"
IFACE = {"calculator", "escape", "file", "item", "map", "novel",
         "preview", "room", "save", "start", "topview"}

WHITE, BLACK = (248, 248, 248), (8, 8, 8)
RED = (248, 32, 32)


def nearest(palette, rgb):
    return min(range(1, 256),
               key=lambda i: sum((a - b) ** 2 for a, b in zip(palette[i], rgb)))


def erase(img, bbox):
    """Apaga o retângulo interpolando o fundo linha a linha."""
    x0, y0, x1, y1 = bbox
    pal, px, w = img.palette, img.pixels, img.w
    for y in range(y0, y1 + 1):
        # vizinhos opacos mais próximos (índice 0 é transparente e a
        # cor palette[0] é lixo — não pode entrar na interpolação)
        lx = x0 - 1
        while lx > 0 and not px[y * w + lx]:
            lx -= 1
        rx = x1 + 1
        while rx < w - 1 and not px[y * w + rx]:
            rx += 1
        left = pal[px[y * w + lx]] if px[y * w + lx] else pal[px[y * w + rx]]
        right = pal[px[y * w + rx]] if px[y * w + rx] else left
        for x in range(x0, x1 + 1):
            t = (x - x0 + 1) / (x1 - x0 + 2)
            rgb = tuple(round(a + (b - a) * t) for a, b in zip(left, right))
            px[y * w + x] = nearest(pal, rgb)


def fill(img, bbox, rgb):
    """Preenche com cor sólida; rgb=None = transparente (índice 0)."""
    x0, y0, x1, y1 = bbox
    idx = 0 if rgb is None else nearest(img.palette, rgb)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            img.pixels[y * img.w + x] = idx


def dominant(img, bbox):
    x0, y0, x1, y1 = bbox
    c = Counter(img.pixels[y * img.w + x]
                for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)
                if img.pixels[y * img.w + x])
    return img.palette[c.most_common(1)[0][0]]


def draw_text(img, text, cx, cy, size, color, outline=BLACK, max_w=None,
              align="center"):
    """Texto centrado em (cx, cy) (ou à esquerda de cx se align='left'),
    reduzindo a fonte até caber em max_w."""
    while True:
        font = ImageFont.truetype(FONT, size * 4)
        mask = Image.new("L", (img.w * 4, img.h * 4), 0)
        d = ImageDraw.Draw(mask)
        box = d.textbbox((0, 0), text, font=font)
        tw, th = box[2] - box[0], box[3] - box[1]
        if max_w is None or tw // 4 <= max_w or size <= 6:
            break
        size -= 1
    x = cx * 4 - box[0] if align == "left" else cx * 4 - tw // 2 - box[0]
    d.text((x, cy * 4 - th // 2 - box[1]), text, font=font, fill=255)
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
    return size


# Ops: ("erase", bbox) ("fill", bbox, rgb|None) ("filldom", bbox)
#      ("text", texto, cx, cy, tamanho, cor, contorno|None, larg_max[, align])
EDITS = {}


def add(rel, ops):
    assert rel not in EDITS, rel
    EDITS[rel] = ops


def puzzle_files(name):
    return sorted(p for p in MINI.rglob(name)
                  if p.parent.parent.name not in IFACE)


def rel(p):
    return str(p.relative_to(ROOT / "extraido"))


# --- Back -> Voltar / Reset -> Reiniciar (botões 64x32 e nonary 56x32) ---
def btn(text, w):
    cx = w // 2
    return [("erase", (10, 8, w - 11, 24)),
            ("text", text, cx, 16, 13, WHITE, BLACK, w - 12)]


for p in puzzle_files("icon_quit.dat"):
    add(rel(p), btn("Voltar", 64))
for p in puzzle_files("icon_reset.dat"):
    ops = btn("Reiniciar", 64)
    if p.parent.parent.name == "a51_anagram":  # espelhado: texto deslocado
        ops[0] = ("erase", (2, 5, 52, 24))
    add(rel(p), ops)
add("bg/minigame/a42_nonarygame/resource/icon_quit_nonary.dat",
    btn("Voltar", 56))
add("bg/minigame/a42_nonarygame/resource/icon_reset_nonary.dat",
    btn("Reiniciar", 56))
MIRRORED = {"bg/minigame/a51_anagram/resource/icon_reset.dat"}

# --- ERROR -> ERRO ---
add("bg/minigame/a41_password/resource/text_error.dat", [
    ("filldom", (0, 0, 231, 63)),
    ("text", "ERRO", 116, 32, 58, (248, 0, 0), None, 205)])
for folder in ("c32_brainwaves1", "c32_brainwaves2"):
    add(f"bg/minigame/{folder}/resource/message_error.dat", [
        ("fill", (4, 4, 107, 19), None),
        ("text", "ERRO", 56, 12, 18, RED, None, 100)])
add("bg/minigame/c21_inputdevice/resource/error.dat", [
    ("fill", (2, 5, 69, 26), (0, 0, 0)),
    ("text", "erro", 36, 16, 17, (248, 48, 48), None, 64)])

# --- Frases de erro do nonarygame (barra vermelha, texto preto) ---
for name, text in [
        ("error_1.dat", "Ainda faltam números."),
        ("error_2.dat", "Essa combinação não abre a porta."),
        ("error_3.dat", "Você não pode usar esse número.")]:
    add(f"bg/minigame/a42_nonarygame/resource/{name}", [
        ("filldom", (3, 3, 236, 28)),
        ("text", text, 7, 16, 11, (16, 16, 16), None, 228, "left")])

# --- Faixa de falha do lightsout ---
add("bg/minigame/b21_lightsout/resource/failed.dat", [
    ("fill", (0, 0, 255, 15), (0, 0, 0)),
    ("text", "ESTE QUARTO TOQUE É O SEU FIM.", 128, 6, 10,
     (248, 0, 0), None, 250)])

# --- Spin roulette -> Girar roleta ---
add("bg/minigame/b12_slot/resource/turn.dat", [
    ("erase", (3, 7, 68, 23)),
    ("text", "Girar roleta", 36, 15, 11, WHITE, BLACK, 62)])

# --- On/Off do painel (a11) -> Lig./Desl. ---
for name, text in [("icon_changepanel_on.dat", "Lig."),
                   ("icon_changepanel_off.dat", "Desl.")]:
    add(f"bg/minigame/a11_trickingpicture/resource/{name}", [
        ("erase", (7, 17, 35, 29)),
        ("text", text, 21, 23, 11, WHITE, BLACK, 27)])

# --- ON/OFF dos brainwaves -> LIG/DESL (cor conforme o estado) ---
GREEN_ON, GREEN_OFF = (8, 248, 64), (0, 128, 32)
RED_ON, RED_OFF = (248, 32, 32), (128, 16, 16)
add("bg/minigame/c32_brainwaves1/resource/buttonoff.dat", [
    ("fill", (4, 4, 27, 14), None), ("fill", (4, 19, 27, 29), None),
    ("text", "LIG", 16, 9, 10, GREEN_OFF, None, 25),
    ("text", "DESL", 16, 24, 9, RED_ON, None, 25)])
add("bg/minigame/c32_brainwaves1/resource/buttonon.dat", [
    ("fill", (4, 4, 27, 14), None), ("fill", (4, 19, 27, 29), None),
    ("text", "LIG", 16, 9, 10, GREEN_ON, None, 25),
    ("text", "DESL", 16, 24, 9, RED_OFF, None, 25)])
for name, off_color in [("buttonoff.dat", RED_ON),
                        ("buttonon_1.dat", RED_OFF),
                        ("buttonon_2.dat", RED_OFF)]:
    add(f"bg/minigame/c32_brainwaves2/resource/{name}", [
        ("fill", (4, 34, 27, 44), None),
        ("text", "DESL", 16, 39, 9, off_color, None, 25)])

# --- STOP do leme -> PARE (o STOP do telégrafo fica: é sequência citada) ---
for p in puzzle_files("icon_rstop.dat") + puzzle_files("icon_lstop.dat"):
    img = at6p.load_image(p)
    if img.w > img.h:  # horizontal 80x48
        ops = [("filldom", (5, 8, 74, 39)),
               ("text", "PARE", 40, 24, 22, WHITE, None, 66)]
    else:              # vertical, letras empilhadas
        ops = [("filldom", (4, 4, img.w - 5, 75))]
        for i, ch in enumerate("PARE"):
            ops.append(("text", ch, img.w // 2, 15 + i * 18, 17,
                        WHITE, None, 30))
    add(rel(p), ops)
# a31: o icon_lstop tem o nome corrompido (bytes SJIS) no extraído
for p in sorted((MINI / "a31_helm" / "resource").glob("*rtop.dat")):
    add(rel(p), [("filldom", (5, 8, 74, 39)),
                 ("text", "PARE", 40, 24, 22, WHITE, None, 66)])

# --- Moves -> Passos ---
add("bg/minigame/b32_oshiguruma/resource/icon_kaisu.dat", [
    ("fill", (0, 0, 31, 15), None),
    ("text", "Passos", 16, 8, 9, WHITE, BLACK, 31)])

# --- Manual do Pushmaster 5000 (bg_torisetu, 256x192) ---
INK, QUOTE = (32, 32, 32), (216, 0, 0)
torisetu = [("filldom", (88, 2, 255, 84)),     # bullets (diagramas abaixo)
            ("filldom", (6, 104, 108, 140)),   # citação vermelha
            ("filldom", (110, 140, 255, 191))]  # legendas dos botões
for text, y in [("• Você pode se mover em", 10),
                ("quatro direções. Não pode", 23),
                ("se mover na diagonal.", 36),
                ("• Se os movimentos do", 54),
                ("Pushmaster 5000 passarem", 67),
                ("da bateria, ele reinicia.", 80)]:
    torisetu.append(("text", text, 92, y, 10, INK, None, 160, "left"))
for text, y in [('"Não consegue levantar', 122),
                ('objetos pesados."', 136)]:
    torisetu.append(("text", text, 12, y, 10, QUOTE, None, 112, "left"))
for left, right, y in [("Reiniciar", "repetir comando", 156),
                       ("Voltar", "comando de sair", 171),
                       ("Alavanca", "iniciar comando", 186)]:
    torisetu.append(("text", left, 114, y, 10, INK, None, 56, "left"))
    torisetu.append(("text", right, 172, y, 10, INK, None, 82, "left"))
add("bg/minigame/b32_oshiguruma/resource/bg_torisetu.dat", torisetu)


def flip(img):
    px, w, h = img.pixels, img.w, img.h
    img.pixels = bytearray(px[y * w + (w - 1 - x)]
                           for y in range(h) for x in range(w))


def main():
    done = []
    for relpath, ops in sorted(EDITS.items()):
        src = ROOT / "extraido" / relpath
        raw = src.read_bytes()
        img = at6p.load_image(src)
        orig_sir0 = at6p.decode(raw) if raw[:4] == b"AT6P" else raw
        orig_pixels = bytes(img.pixels)
        if relpath in MIRRORED:
            flip(img)
        for op in ops:
            if op[0] == "erase":
                erase(img, op[1])
            elif op[0] == "fill":
                fill(img, op[1], op[2])
            elif op[0] == "filldom":
                fill(img, op[1], dominant(img, op[1]))
            else:
                _, text, cx, cy, size, color, outline, maxw, *rest = op
                draw_text(img, text, cx, cy, size, color, outline, maxw,
                          rest[0] if rest else "center")
        if relpath in MIRRORED:
            flip(img)
        assert bytes(img.pixels) != orig_pixels, relpath
        out = at6p.save_image(img, src, OUT / relpath)
        # prova de ida-e-volta: pixels, paleta, células e resto do SIR0
        back = at6p.load_image(OUT / relpath)
        assert bytes(back.pixels) == bytes(img.pixels), relpath
        assert back.palette == img.palette and back.cells == img.cells, relpath
        new_sir0 = at6p.decode(out) if out[:4] == b"AT6P" else out
        a, b = bytearray(orig_sir0), bytearray(new_sir0)
        lo, hi = img.pix_off, img.pix_off + len(img.pixels)
        assert a[:lo] == b[:lo] and a[hi:] == b[hi:], relpath
        done.append((relpath, len(raw), len(out)))
    print(f"{len(done)} gráficos de puzzle redesenhados em build/texturas/")
    for relpath, a, b in done:
        print(f"  {relpath}: {a} -> {b} bytes")
    # folha de prova (a51 mostrado desespelhado, como aparece no jogo)
    thumbs = []
    for relpath, _, _ in done:
        im = at6p.load_image(OUT / relpath)
        if relpath in MIRRORED:
            flip(im)
        t = Image.new("RGBA", (im.w, im.h), (30, 30, 45, 255))
        pal = [(30, 30, 45, 255)] + [c + (255,) for c in im.palette[1:]]
        t.putdata([pal[b] for b in im.pixels])
        if im.w <= 80:
            t = t.resize((im.w * 2, im.h * 2), Image.NEAREST)
        label = relpath.split("minigame/")[1]
        if relpath in MIRRORED:
            label += " (espelhado no arquivo)"
        thumbs.append((label, t))
    W = 640
    H = sum(t.height + 14 for _, t in thumbs)
    sheet = Image.new("RGB", (W, H), (18, 18, 28))
    d = ImageDraw.Draw(sheet)
    y = 0
    for name, t in thumbs:
        sheet.paste(t, (300, y), t)
        d.text((2, y + 2), name, fill=(255, 255, 0))
        y += t.height + 14
    sheet.save(ROOT / "build" / "texturas_puzzles_folha.png")
    print("folha de prova: build/texturas_puzzles_folha.png", sheet.size)


if __name__ == "__main__":
    main()
