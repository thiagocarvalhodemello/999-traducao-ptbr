#!/usr/bin/env python3
"""Redesenha em PT-BR a escrita de cenário das salas bg/a01..c32.

Inventário (2026-12-18): 3.143 AT6P = 1.282 no nível da sala
(439 cenas/closes + 497 objetos "@" + 346 transições) + 1.861 em
outline/ (contornos amarelos de hotspot, sem texto). Por nome
decodificado (cp932) 392 candidatos com palavra de escrita/objeto;
inspeção visual de folhas de contato de todas as 439 cenas e 497
objetos (build/inventario_cenario/, local).

Decisões caso a caso:
- REDESENHAR (interface do puzzle / rótulo funcional legível):
  * a42 ゼロの机■ゲーム説明: botões Check/Reset/Back ->
    Conferir/Reiniciar/Voltar (tela plana de interface).
  * b12 バカラテーブル: BANKER/PLAYER -> BANCA/JOGADOR (rótulos
    das posições de aposta, legíveis e funcionais; sem dependência
    de grafia nos diálogos).
- MANTER diegético/literal (escrita da ficção, glossário manda):
  LOCK/OPEN/OK (a31/a32/b12/c21/a42), zero nos monitores (a32),
  EMERGENCE (c31), ALL/ICE (a42), SHELDRAKE-5 e numerais romanos
  (a41), lombadas OPEN HERE/BULB (acróstico, a41), L/R em sangue
  (c21), letras E/D/B/F no vidro (c32), 634+ no cabo (c21), porta
  "5" (a01), porta A (b31), placas A-E, cartas/nipes, números de
  caixas/teclados (C/E = CLEAR/ENTER, glossário), relógios,
  termômetro, bússola, tabela de bases (a32), símbolos do
  キャンパス (b12) e do slot (b12).
- MANTER fotográfico/ilegível (conteúdo vem pelo texto do jogo):
  bilhetes e papéis em rabisco (a01メモ, a21カルテ e papel da
  caixa, a32紙/資料, a42資料, c31メモ), placa cursiva borrada
  "preparation room" (a21; PT não cabe legível em 60x9px), painel
  de partidas borrado (a31電光掲示板), mostrador do telégrafo
  (a31), mapas/cartas sem rótulo legível (a31/a42/b11), lombadas
  de livros, rótulos de frascos, partituras, fotos e quadros.

Método: decodifica (10_at6p), apaga só a região do texto (interpolação
vertical do fundo listrado nos botões; troca dos pixels amarelos/
vermelhos pelo feltro no bacará), desenha o PT-BR no mesmo
estilo/paleta (reusa erase/draw_text/nearest de 11_texturas),
quantiza para a paleta original e recodifica. Saída local em
build/texturas/bg/<sala>/ + folha build/texturas_cenario_folha.png.
Prova: ida-e-volta de pixels/paleta/células e diff só nas caixas
editadas.
"""
import sys
from pathlib import Path
from importlib import import_module

sys.path.insert(0, str(Path(__file__).parent))
at6p = import_module("10_at6p")
tex = import_module("11_texturas")  # erase/draw_text/nearest/FONT

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "texturas"
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"


def dec(name):
    try:
        return bytes(ord(c) for c in name).decode("cp932")
    except Exception:
        return name


def find(room, decoded_name):
    for f in sorted((ROOT / "extraido" / "bg" / room).glob("*.dat")):
        if dec(f.name) == decoded_name:
            return f
    raise FileNotFoundError(f"{room}/{decoded_name}")


def column_erase(img, bbox):
    """Apaga bbox interpolando verticalmente, coluna a coluna,
    entre as linhas limpas acima e abaixo (preserva as listras
    verticais do botão)."""
    x0, y0, x1, y1 = bbox
    pal = img.palette
    for x in range(x0, x1 + 1):
        top = pal[img.pixels[(y0 - 1) * img.w + x]]
        bot = pal[img.pixels[(y1 + 1) * img.w + x]]
        for y in range(y0, y1 + 1):
            t = (y - y0 + 1) / (y1 - y0 + 2)
            rgb = tuple(round(a + (b - a) * t)
                        for a, b in zip(top, bot))
            img.pixels[y * img.w + x] = tex.nearest(pal, rgb)


def felt_erase(img, bbox):
    """Apaga as letras do feltro: pixel que não é feltro verde nem
    linha branca vira feltro amostrado na vertical."""
    x0, y0, x1, y1 = bbox
    pal = img.palette
    src = bytes(img.pixels)

    def is_felt(rgb):
        r, g, b = rgb
        return g > r and g >= b and g < 110

    def is_line(rgb):
        r, g, b = rgb
        return g >= 110 and r > 80 and g >= r

    fallback = tex.nearest(pal, (0, 72, 44))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = pal[src[y * img.w + x]]
            if is_felt(c) or is_line(c):
                continue
            for dy in (-6, 6, -9, 9, -12, 12, -4, 4, -15, 15):
                ny = y + dy
                if 0 <= ny < img.h and \
                        is_felt(pal[src[ny * img.w + x]]):
                    img.pixels[y * img.w + x] = src[ny * img.w + x]
                    break
            else:
                img.pixels[y * img.w + x] = fallback


def draw_rotated(img, text, cx, cy, size, color, angle, max_w):
    """Texto inclinado (perspectiva do feltro), supersample 4x."""
    while True:
        font = ImageFont.truetype(SERIF, size * 4)
        probe = ImageDraw.Draw(Image.new("L", (8, 8)))
        box = probe.textbbox((0, 0), text, font=font)
        if (box[2] - box[0]) // 4 <= max_w or size <= 6:
            break
        size -= 1
    tw, th = box[2] - box[0], box[3] - box[1]
    layer = Image.new("L", (tw + 16, th + 16), 0)
    ImageDraw.Draw(layer).text((8 - box[0], 8 - box[1]), text,
                               font=font, fill=255)
    # PIL roda anti-horário; angle>0 = desce para a direita na tela
    layer = layer.rotate(-angle, resample=Image.BICUBIC, expand=True)
    small = layer.resize((layer.width // 4, layer.height // 4),
                         Image.LANCZOS)
    idx = tex.nearest(img.palette, color)
    ox, oy = round(cx - small.width / 2), round(cy - small.height / 2)
    for y in range(small.height):
        for x in range(small.width):
            if small.getpixel((x, y)) > 110:
                nx, ny = ox + x, oy + y
                if 0 <= nx < img.w and 0 <= ny < img.h:
                    img.pixels[ny * img.w + nx] = idx


# (sala, nome decodificado, caixas editadas, função de edição)
def edit_game(img):
    # botões x204-252, bordas y80-106/112-140/145-173 (medidas)
    for text, cy, y0, y1 in [("Conferir", 93, 86, 101),
                             ("Reiniciar", 126, 118, 133),
                             ("Voltar", 159, 151, 166)]:
        column_erase(img, (206, y0, 250, y1))
        tex.draw_text(img, text, 228, cy, 11, (196, 246, 246),
                      outline=(24, 44, 74), max_w=42)
    return [(204, 85, 252, 172)]


def edit_baccarat(img):
    boxes = [(4, 60, 86, 98), (170, 58, 252, 96)]
    for b in boxes:
        felt_erase(img, b)
    yellow, red = (150, 160, 40), (170, 40, 36)
    draw_rotated(img, "BANCA", 47, 69, 11, yellow, 16, 48)
    draw_rotated(img, "BANCA", 205, 67, 11, yellow, -16, 48)
    draw_rotated(img, "JOGADOR", 40, 84, 12, red, 14, 62)
    draw_rotated(img, "JOGADOR", 215, 81, 12, red, -14, 62)
    return boxes


EDITS = [
    ("a42", "ゼロの机■ゲーム説明.dat", edit_game),
    ("b12", "バカラテーブル.dat", edit_baccarat),
]


def render(img, scale=2):
    out = Image.new("RGBA", (img.w, img.h), (30, 30, 45, 255))
    px = out.load()
    for i, b in enumerate(img.pixels):
        if b:
            px[i % img.w, i // img.w] = img.palette[b] + (255,)
    return out.resize((img.w * scale, img.h * scale), Image.NEAREST)


def main():
    done = []
    for room, name, edit in EDITS:
        src = find(room, name)
        img = at6p.load_image(src)
        orig = at6p.load_image(src)
        orig_pixels = bytes(img.pixels)
        boxes = edit(img)
        out_path = OUT / "bg" / room / src.name
        out = at6p.save_image(img, src, out_path)
        # prova de ida-e-volta
        back = at6p.load_image(out_path)
        assert bytes(back.pixels) == bytes(img.pixels), name
        assert back.palette == img.palette and back.cells == img.cells, name
        assert bytes(img.pixels) != orig_pixels, name
        # diff só dentro das caixas editadas
        changed = 0
        for i, (a, b) in enumerate(zip(orig_pixels, img.pixels)):
            if a != b:
                changed += 1
                x, y = i % img.w, i // img.w
                assert any(x0 <= x <= x1 and y0 <= y <= y1
                           for x0, y0, x1, y1 in boxes), (name, x, y)
        done.append((room, name, orig, img, len(src.read_bytes()),
                     len(out), changed))
        print(f"{room}/{name}: {len(src.read_bytes())} -> {len(out)} "
              f"bytes, {changed} pixels alterados")
    # folha de prova antes/depois
    W = 256 * 2 * 2 + 12
    H = sum(192 * 2 + 22 for _ in done)
    sheet = Image.new("RGB", (W, H), (18, 18, 28))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 15)
    y = 0
    for room, name, orig, img, *_ in done:
        sheet.paste(render(orig), (2, y))
        sheet.paste(render(img), (256 * 2 + 8, y))
        d.text((2, y + 192 * 2 + 3),
               f"{room}/{name}  antes | depois", fill=(255, 255, 0),
               font=font)
        y += 192 * 2 + 22
    sheet.save(ROOT / "build" / "texturas_cenario_folha.png")
    print(f"{len(done)} gráficos redesenhados em build/texturas/; "
          f"folha build/texturas_cenario_folha.png {sheet.size}")


if __name__ == "__main__":
    main()
