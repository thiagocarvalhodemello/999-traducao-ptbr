#!/usr/bin/env python3
"""Codec AT5PX + textura dos itens 3D (.b3d) do 999 (DS) e redesenho PT-BR.

Formato (provado nos 159 arquivos de extraido/item/*.b3d):
  AT5PX é da família PX da Chunsoft (AT4PX/PKDPX de Pokémon Mystery
  Dungeon; algoritmo público no crate pmd_pkdpx / skytemple-files).
  Cabeçalho de 20 bytes: magic "AT5PX", u16 tamanho comprimido (=
  tamanho do arquivo), 9 bytes de "control flags", u32 tamanho
  descomprimido. Difere do AT4PX (tamanho descomprimido u16, header
  de 18) e iguala o PKDPX nesse campo.
  Corpo: blocos de 1 byte de flags (MSB primeiro) + 8 tokens.
    bit 1: literal (1 byte).
    bit 0: token de cópia; primeiro byte = (hi<<4)|lo.
      - se hi está nos control flags (índice idx): token de 1 byte que
        expande para 2 bytes formados pelo nibble lo repetido 4 vezes,
        com ajustes +/-1 conforme idx (ver _special_bytes).
      - senão: token de 2 bytes; comprimento = hi+3 (3..18),
        distância = 4096 - (lo*256 + segundo_byte) (1..4096),
        copia do já decodificado (sobreposição permitida).
  Decodificado é um SIR0 de modelo 3D "v102": nome da textura em
  +0x10, uma única textura por arquivo — descritor (nome, 0, paleta,
  pixels, 4, 4) apontado por relocação; paleta de 256 cores BGR555
  (512 bytes) e pixels lineares 8bpp 128x128 (16384 bytes; 4,4 são
  os expoentes de tamanho do DS: 8<<4=128).

Codificador nosso: tokenização gulosa (literal / especial / cópia)
preservando os control flags do original; se o
resultado ficar menor que o original, degrada tokens (cópia/especial
-> literais) até igualar o tamanho exato do arquivo original.

Uso:
  17_itens_at5p.py autoteste          # ida-e-volta nos 159 .b3d
  17_itens_at5p.py inventario         # PNGs em build/inventario_itens/
  17_itens_at5p.py redesenhar         # build/texturas/item/*.b3d + prova
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ITEM = ROOT / "extraido" / "item"


def _special_bytes(idx, lo):
    """Os 2 bytes que o token especial (índice idx, nibble lo) gera."""
    if idx == 0:
        v = (lo << 4) | lo
        return bytes([v, v])
    nv = lo + (1 if idx == 1 else -1 if idx == 5 else 0)
    ny = [nv, nv, nv, nv]
    if idx <= 4:
        ny[idx - 1] -= 1
    else:
        ny[idx - 5] += 1
    return bytes([((ny[0] & 15) << 4) | (ny[1] & 15),
                  ((ny[2] & 15) << 4) | (ny[3] & 15)])


# mapa (b0,b1) -> (idx, lo) para o codificador, por conjunto de flags
def _special_map(ctrl):
    m = {}
    for idx, hi in enumerate(ctrl):
        for lo in range(16):
            m.setdefault(_special_bytes(idx, lo), (hi, lo))
    return m


def decode(data: bytes) -> bytes:
    if data[:5] != b"AT5PX":
        raise ValueError("sem magic AT5PX")
    ctrl = list(data[7:16])
    dlen = struct.unpack_from("<I", data, 16)[0]
    pos = 20
    out = bytearray()
    while len(out) < dlen:
        flag = data[pos]
        pos += 1
        for i in range(8):
            if len(out) >= dlen:
                break
            bit = (flag >> (7 - i)) & 1
            b = data[pos]
            pos += 1
            if bit:
                out.append(b)
            else:
                hi, lo = b >> 4, b & 15
                if hi in ctrl:
                    out += _special_bytes(ctrl.index(hi), lo)
                else:
                    b2 = data[pos]
                    pos += 1
                    dist = 4096 - (lo * 256 + b2)
                    start = len(out) - dist
                    if start < 0:
                        raise ValueError("cópia antes do início")
                    for k in range(hi + 3):
                        out.append(out[start + k])
    if pos != len(data):
        raise ValueError(f"consumiu {pos} de {len(data)} bytes")
    return bytes(out)


def _parse(data: bytes, ctrl):
    """Tokenização gulosa (literal / especial / cópia mais longa numa
    janela de 4096, via índice de trincas). Fica consistentemente
    menor que o arquivo original; encode() degrada até o tamanho alvo."""
    from collections import defaultdict
    spec = _special_map(ctrl)
    ctrlset = set(ctrl)
    n = len(data)
    index = defaultdict(list)
    tokens = []
    pos = 0

    def add(i):
        if i + 3 <= n:
            index[data[i:i + 3]].append(i)

    while pos < n:
        best_len = 0
        best_dist = None
        if pos + 3 <= n:
            seen = 0
            for cand in reversed(index.get(data[pos:pos + 3], ())):
                dist = pos - cand
                if dist > 4096:
                    break
                seen += 1
                if seen > 32:
                    break
                length = 3
                maxlen = min(18, n - pos)
                while length < maxlen and \
                        data[pos + length] == data[pos + length - dist]:
                    length += 1
                if length > best_len:
                    best_len, best_dist = length, dist
                    if best_len >= maxlen:
                        break
        length = best_len
        while length >= 3 and (length - 3) in ctrlset:
            length -= 1
        hit = spec.get(data[pos:pos + 2]) if pos + 2 <= n else None
        if length >= 4 or (length == 3 and not hit):
            v = 4096 - best_dist
            tokens.append(("copy", length,
                           bytes([((length - 3) << 4) | (v >> 8),
                                  v & 255])))
            for i in range(pos, pos + length):
                add(i)
            pos += length
        elif hit:
            hi, lo = hit
            tokens.append(("spec", 2, bytes([(hi << 4) | lo])))
            add(pos)
            add(pos + 1)
            pos += 2
        else:
            tokens.append(("lit", 1, bytes([data[pos]])))
            add(pos)
            pos += 1
    return tokens


def _assemble(tokens, ctrl, dlen):
    body = bytearray()
    for i in range(0, len(tokens), 8):
        group = tokens[i:i + 8]
        flag = 0
        for j, (kind, _ln, _b) in enumerate(group):
            if kind == "lit":
                flag |= 1 << (7 - j)
        body.append(flag)
        for _kind, _ln, b in group:
            body += b
    total = 20 + len(body)
    hdr = bytearray(20)
    hdr[0:5] = b"AT5PX"
    struct.pack_into("<H", hdr, 5, total)
    hdr[7:16] = bytes(ctrl)
    struct.pack_into("<I", hdr, 16, dlen)
    return bytes(hdr) + bytes(body)


def _size_of(tokens):
    return 20 + (len(tokens) + 7) // 8 + sum(len(b) for _k, _l, b in tokens)


def encode(data: bytes, ctrl, target_size=None) -> bytes:
    """Recodifica preservando control flags. Se target_size for dado e
    o resultado ficar menor, degrada tokens (cópia/especial -> literais)
    até igualar o tamanho exato: fase grossa degradando cópias longas e
    ajuste fino por DP (subset-sum sobre delta de bytes/tokens)."""
    tokens = _parse(data, ctrl)
    if target_size is None or _size_of(tokens) >= target_size:
        return _assemble(tokens, ctrl, len(data))
    ctrlset = set(ctrl)

    def outs_of(toks):
        outs, pos = [], 0
        for _kind, ln, _b in toks:
            outs.append(data[pos:pos + ln])
            pos += ln
        return outs

    def options(tok, out):
        """Degradações de um token: lista de novos tokens."""
        kind, ln, b = tok
        if kind == "lit":
            return []
        cands = [[("lit", 1, bytes([c])) for c in out]]
        if kind == "copy" and ln > 3:
            v = ((b[0] & 15) << 8) | b[1]
            for keep in range(3, ln):
                hi = keep - 3
                if hi in ctrlset:
                    continue
                cands.append([("copy", keep,
                               bytes([(hi << 4) | (v >> 8), v & 255]))] +
                             [("lit", 1, bytes([c])) for c in out[keep:]])
        return cands

    # fase grossa: degrada cópias longas enquanto sobra margem
    while target_size - _size_of(tokens) > 48:
        need = target_size - _size_of(tokens)
        outs = outs_of(tokens)
        progressed = False
        new_tokens = []
        ntok = len(tokens)
        for tok, out in zip(tokens, outs):
            kind, ln, _b = tok
            if need > 48 and kind == "copy" and ln >= 8:
                repl = [("lit", 1, bytes([c])) for c in out]
                # delta exato dado o nº atual de tokens (flags a cada 8)
                delta = (ln - 2) + (ntok + ln - 1 + 7) // 8 \
                    - (ntok + 7) // 8
                if delta <= need - 48:
                    new_tokens += repl
                    need -= delta
                    ntok += ln - 1
                    progressed = True
                    continue
            new_tokens.append(tok)
        tokens = new_tokens
        if not progressed:
            break

    # ajuste fino exato
    need = target_size - _size_of(tokens)
    if need > 0:
        outs = outs_of(tokens)
        ntok = len(tokens)
        nbytes = sum(len(b) for _k, _l, b in tokens)
        base_flag = (ntok + 7) // 8
        # pool de tokens degradáveis (os primeiros bastam)
        pool = []
        for i, (tok, out) in enumerate(zip(tokens, outs)):
            opts = []
            for new in options(tok, out):
                dbytes = sum(len(b) for _k, _l, b in new) - len(tok[2])
                dtok = len(new) - 1
                if 0 < dbytes <= need:
                    opts.append((dbytes, dtok, new))
            if opts:
                pool.append((i, opts))
            if len(pool) >= 160:
                break
        # DP: (delta_bytes, delta_tokens) -> [(índice, novos_tokens)]
        dp = {(0, 0): []}
        found = None
        for i, opts in pool:
            ndp = dict(dp)
            for (db, dt), path in dp.items():
                for dbytes, dtok, new in opts:
                    key = (db + dbytes, dt + dtok)
                    if key[0] > need or key in ndp:
                        continue
                    ndp[key] = path + [(i, new)]
                    total = (20 + (ntok + key[1] + 7) // 8
                             + nbytes + key[0])
                    if total == target_size:
                        found = ndp[key]
                        break
                if found is not None:
                    break
            dp = ndp
            if found is not None:
                break
        if found is None:
            raise ValueError(
                f"sem ajuste fino para delta {need} "
                f"(tamanho {_size_of(tokens)}, alvo {target_size})")
        repl = dict(found)
        tokens = [t for i, tok in enumerate(tokens)
                  for t in repl.get(i, [tok])]
    if _size_of(tokens) != target_size:
        raise ValueError(f"tamanho {_size_of(tokens)} != alvo {target_size}")
    return _assemble(tokens, ctrl, len(data))


class ItemModel:
    """SIR0 v102 decodificado: 1 textura 128x128 8bpp + paleta BGR555."""

    def __init__(self, data: bytes):
        if data[:4] != b"SIR0":
            raise ValueError("sem magic SIR0")
        self.data = bytearray(data)
        self.sub, self.rel = struct.unpack_from("<II", data, 4)
        # relocações (deltas varint 7 bits big-endian, termina em 0)
        pos = self.rel
        cur = 0
        self.relocs = []
        while True:
            val = 0
            while True:
                b = data[pos]
                pos += 1
                val = (val << 7) | (b & 0x7F)
                if not b & 0x80:
                    break
            if val == 0:
                break
            cur += val
            self.relocs.append(cur)
        # descritor da textura: campo relocado apontando para o nome (+0x10)
        desc = None
        for r in self.relocs:
            if struct.unpack_from("<I", data, r)[0] == 0x10:
                desc = r
                break
        if desc is None:
            raise ValueError("descritor de textura não encontrado")
        self.desc = desc
        _name, _zero, self.pal_off, self.pix_off = \
            struct.unpack_from("<IIII", data, desc)
        d1, d2 = struct.unpack_from("<HH", data, desc + 16)
        self.w, self.h = 8 << d1, 8 << d2
        end = data.find(b"\0", 0x10)
        self.tex_name = data[0x10:end].decode("ascii", "replace")
        self.pixels = bytearray(
            data[self.pix_off:self.pix_off + self.w * self.h])
        self.palette = []
        for i in range(256):
            v = struct.unpack_from("<H", data, self.pal_off + i * 2)[0]
            self.palette.append(((v & 31) << 3, ((v >> 5) & 31) << 3,
                                 ((v >> 10) & 31) << 3))

    def to_bytes(self):
        out = bytearray(self.data)
        out[self.pix_off:self.pix_off + len(self.pixels)] = self.pixels
        return bytes(out)

    def render(self, path=None):
        from PIL import Image
        img = Image.new("RGB", (self.w, self.h))
        img.putdata([self.palette[b] for b in self.pixels])
        if path:
            img.save(path)
        return img


def load_item(path):
    raw = Path(path).read_bytes()
    return raw, ItemModel(decode(raw))


def save_item(model: ItemModel, orig_raw: bytes, out_path):
    ctrl = list(orig_raw[7:16])
    out = encode(model.to_bytes(), ctrl, target_size=len(orig_raw))
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(out)
    return out


def _nome(f: Path) -> str:
    try:
        return bytes(ord(c) for c in f.name).decode("cp932")
    except Exception:
        return f.name


def autoteste():
    files = sorted(ITEM.glob("*.b3d"))
    ok = same = 0
    for f in files:
        raw = f.read_bytes()
        dec = decode(raw)
        model = ItemModel(dec)
        assert (model.w, model.h) == (128, 128), (f, model.w, model.h)
        enc = encode(dec, list(raw[7:16]), target_size=len(raw))
        if decode(enc) == dec:
            ok += 1
        else:
            print("FALHA ida-e-volta:", _nome(f))
        if len(enc) == len(raw):
            same += 1
        else:
            print("tamanho difere:", _nome(f), len(enc), len(raw))
    print(f"AT5PX: {ok}/{len(files)} ida-e-volta OK, "
          f"{same} com o mesmo tamanho do original")
    return 0 if ok == same == len(files) else 1


def inventario():
    from PIL import Image, ImageDraw
    outdir = ROOT / "build" / "inventario_itens"
    outdir.mkdir(parents=True, exist_ok=True)
    files = sorted(ITEM.glob("*.b3d"))
    thumbs = []
    for i, f in enumerate(files):
        _raw, model = load_item(f)
        img = model.render()
        img.save(outdir / f"{i:03d}_{model.tex_name}.png")
        thumbs.append((i, _nome(f), model.tex_name, img))
    # folhas de contato 8 colunas, miniatura 128 + legenda
    cols, tw, th = 8, 140, 168
    per = cols * 5
    for s in range(0, len(thumbs), per):
        part = thumbs[s:s + per]
        sheet = Image.new("RGB", (cols * tw, 5 * th), (255, 255, 255))
        dr = ImageDraw.Draw(sheet)
        for j, (i, nome, tex, img) in enumerate(part):
            x, y = (j % cols) * tw, (j // cols) * th
            sheet.paste(img, (x + 6, y + 22))
            dr.text((x + 4, y + 2), f"{i:03d} {tex}"[:24], fill=(0, 0, 0))
            dr.text((x + 4, y + 12), nome[:22], fill=(90, 90, 90))
        sheet.save(outdir / f"_folha_{s // per}.png")
    print(f"{len(files)} PNGs + folhas em {outdir}")
    for i, nome, tex, _img in thumbs:
        print(f"{i:03d} {nome}  [{tex}]")
    return 0


# ---------------------------------------------------------------- redesenho
FONT_SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
FONT_SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"
FONT_SANS_I = "/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf"


def _nearest(palette, rgb):
    return min(range(256),
               key=lambda i: sum((a - b) ** 2 for a, b in zip(palette[i], rgb)))


def _erase(model, bbox, mode="h"):
    """Apaga o retângulo interpolando o fundo (h: esquerda-direita,
    v: cima-baixo, melhor onde o fundo tem faixas verticais)."""
    x0, y0, x1, y1 = bbox
    pal, px, w, h = model.palette, model.pixels, model.w, model.h
    src = bytes(px)
    if mode == "fill":
        # preenche com a cor mediana dos pixels não-glifo do retângulo
        cols = []
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                r, g, b = pal[src[y * w + x]]
                if r + g + b >= 330 and not (r > g + 40 and r > b + 40):
                    cols.append((r, g, b))
        cols.sort()
        med = cols[len(cols) // 2] if cols else (200, 200, 200)
        idx = _nearest(pal, med)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[y * w + x] = idx
        return
    if mode == "glyph":
        # inpainting: só os pixels de glifo (escuros/saturados) são
        # substituídos, interpolando na linha entre os pixels de fundo
        # mais próximos à esquerda e à direita
        def is_glyph(x, y):
            r, g, b = pal[src[y * w + x]]
            return r + g + b < 330 or (r > g + 40 and r > b + 40)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if not is_glyph(x, y):
                    continue
                xl = x - 1
                while xl >= max(x0 - 4, 0) and is_glyph(xl, y):
                    xl -= 1
                xr = x + 1
                while xr <= min(x1 + 4, w - 1) and is_glyph(xr, y):
                    xr += 1
                if xl < 0 and xr >= w:
                    continue
                if xl < max(x0 - 4, 0):
                    px[y * w + x] = src[y * w + xr]
                elif xr > min(x1 + 4, w - 1):
                    px[y * w + x] = src[y * w + xl]
                else:
                    a, b = pal[src[y * w + xl]], pal[src[y * w + xr]]
                    t = (x - xl) / (xr - xl)
                    rgb = tuple(round(u + (v - u) * t)
                                for u, v in zip(a, b))
                    px[y * w + x] = _nearest(pal, rgb)
        return
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if mode == "v":
                a = pal[src[max(y0 - 1, 0) * w + x]]
                b = pal[src[min(y1 + 1, h - 1) * w + x]]
                t = (y - y0 + 1) / (y1 - y0 + 2)
            else:
                a = pal[src[y * w + max(x0 - 1, 0)]]
                b = pal[src[y * w + min(x1 + 1, w - 1)]]
                t = (x - x0 + 1) / (x1 - x0 + 2)
            rgb = tuple(round(u + (v - u) * t) for u, v in zip(a, b))
            px[y * w + x] = _nearest(pal, rgb)


def _draw(model, segments, cx, cy, size, font_path=FONT_SANS,
          max_w=None, mirror=False, blur=False):
    """Desenha texto centrado; segments = [(texto, cor), ...].
    mirror: espelha horizontalmente (livros, cuja UV inverte no jogo).
    blur: mistura a cor com o fundo (capa de música, texto borrado)."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    if isinstance(segments, str):
        segments = [(segments, (0, 0, 0))]
    while True:
        font = ImageFont.truetype(font_path, size * 4)
        widths = []
        for text, _c in segments:
            box = ImageDraw.Draw(Image.new("L", (8, 8))).textbbox(
                (0, 0), text, font=font)
            widths.append(box[2] - box[0])
        if max_w is None or sum(widths) // 4 <= max_w or size <= 5:
            break
        size -= 1
    total = sum(widths)
    for (text, color), tw in zip(segments, widths):
        mask = Image.new("L", (model.w * 4, model.h * 4), 0)
        d = ImageDraw.Draw(mask)
        box = d.textbbox((0, 0), text, font=font)
        th = box[3] - box[1]
        x = cx * 4 - total // 2 - box[0]
        # avança pelo que já foi desenhado nesta chamada
        x += getattr(_draw, "_off", 0)
        d.text((x, cy * 4 - th // 2 - box[1]), text, font=font, fill=255)
        _draw._off = getattr(_draw, "_off", 0) + tw
        if mirror:
            mask = mask.transpose(Image.FLIP_LEFT_RIGHT)
            # recentra: o espelho em torno do centro da textura desloca;
            # compensa desenhando de novo não é preciso porque o centro
            # do texto (cx) é simétrico em relação a w-cx apenas se
            # cx == w/2; aqui cx=92, w=128 -> centro espelhado = 36.
            # Por isso o chamador passa cx já espelhado (w - cx_real).
        small = mask.resize((model.w, model.h), Image.LANCZOS)
        if blur:
            small = small.filter(ImageFilter.GaussianBlur(1.2))
        idx = _nearest(model.palette, color)
        for yy in range(model.h):
            for xx in range(model.w):
                a = small.getpixel((xx, yy))
                if blur:
                    if a > 24:
                        bg = model.palette[model.pixels[yy * model.w + xx]]
                        t = a / 255.0
                        rgb = tuple(round(c * t + b * (1 - t))
                                    for c, b in zip(color, bg))
                        model.pixels[yy * model.w + xx] = \
                            _nearest(model.palette, rgb)
                elif a > 100:
                    model.pixels[yy * model.w + xx] = idx
    _draw._off = 0


# Edições por índice na lista ordenada de extraido/item/*.b3d
# (índice, nome da textura esperado, [(apagar, segmentos, cx, cy, tam,
#  fonte, larg_max, espelhar, borrar)])
_DARK = (24, 24, 24)
def _book(lines, plaque=(70, 44, 114, 64), size=7):
    # texto espelhado na textura (a UV inverte no jogo): cx passado
    # ao _draw é w - cx_real
    x0, y0, x1, y1 = plaque
    cx_real = (x0 + x1) // 2
    ops = [(plaque, None, 0, 0, 0, FONT_SERIF, None, False, False, "fill")]
    step = (y1 - y0) // len(lines)
    for i, line in enumerate(lines):
        ops.append((None, [(line, _DARK)], 128 - cx_real,
                    y0 + step // 2 + i * step, size,
                    FONT_SERIF, x1 - x0 - 4, True, False))
    return ops


def _thermo():
    return [((44, 106, 84, 121), [("ABERTO", (176, 24, 24))], 62, 111, 6,
             FONT_SANS, 26, False, False, "glyph")]


EDITS = {
    14: ("ink_256", [((82, 84, 106, 98), [("tinta", (8, 8, 8))], 94, 91, 10,
                      FONT_SANS_I, 26, False, False, "fill")]),
    15: ("ethanol_256", [((10, 67, 34, 79), [("Etanol", _DARK)], 22, 73, 9,
                          FONT_SANS, 26, False, False, "fill")]),
    23: ("coin_bag_256", [
        ((18, 68, 72, 98), [("MOEDAS", (16, 32, 48))], 46, 76, 10,
         FONT_SANS, 48, False, False, "glyph"),
        (None, [("DO CASSINO", (16, 32, 48))], 46, 90, 10,
         FONT_SANS, 48, False, False)]),
    63: ("paper_256", [((4, 20, 112, 40),
                         [("Fuja do ", (176, 16, 16)),
                          ("perigo!", _DARK)],
                         58, 30, 15, FONT_SANS_I, 104, False, False)]),
    77: ("thermometer_256", _thermo()),
    78: ("thermometer_957_256", _thermo()),
    79: ("thermometer_957_256", _thermo()),
    84: ("book_baseball00_256", _book(["fundamentos", "do", "beisebol"])),
    85: ("book_cowboys00_256", _book(["caubóis", "e", "índios"])),
    86: ("book_oldjapan00_256", _book(["contos", "do", "Japão antigo"])),
    145: ("book_baseball01_256",
          _book(["fundamentos", "do beisebol"], (68, 72, 100, 88), 6)),
    146: ("book_cowboys01_256",
          _book(["caubóis e", "índios"], (68, 72, 100, 88), 6)),
    147: ("book_oldjapan01_256",
          _book(["contos do", "Japão antigo"], (68, 72, 100, 88), 6)),
    149: ("music_frontcover_256", [
        ((22, 19, 78, 31), [("BIBLIOTECA", (80, 56, 40))], 50, 26, 9,
         FONT_SERIF, 54, False, True, "v"),
        ((22, 38, 78, 64), [("DE MÚSICA", (80, 56, 40))], 50, 52, 10,
         FONT_SERIF, 54, False, True, "v"),
        ((22, 70, 78, 98), [("Autobiografia", (80, 56, 40))], 50, 82, 9,
         FONT_SERIF_I, 54, False, True, "v")]),
}


def redesenhar():
    from PIL import Image, ImageDraw
    files = sorted(ITEM.glob("*.b3d"))
    outdir = ROOT / "build" / "texturas" / "item"
    done = []
    for idx, (tex, ops) in sorted(EDITS.items()):
        src = files[idx]
        raw, model = load_item(src)
        assert model.tex_name == tex, (idx, model.tex_name, tex)
        orig = ItemModel(decode(raw))
        for op in ops:
            bbox, segments, cx, cy, size, font, maxw, mirror, blur = op[:9]
            if bbox:
                _erase(model, bbox, op[9] if len(op) > 9 else "h")
            if segments:
                _draw(model, segments, cx, cy, size, font, maxw,
                      mirror, blur)
        out = save_item(model, raw, outdir / src.name)
        # prova: decodifica o gravado, pixels/paleta/resto conferem,
        # tamanho igual ao original
        back_raw = (outdir / src.name).read_bytes()
        back = ItemModel(decode(back_raw))
        assert bytes(back.pixels) == bytes(model.pixels), src.name
        assert back.palette == model.palette, src.name
        assert len(back_raw) == len(raw), src.name
        # só a região de pixels mudou no SIR0 decodificado
        a, b = orig.to_bytes(), back.to_bytes()
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        assert all(model.pix_off <= i < model.pix_off + 16384
                   for i in diff), src.name
        done.append((idx, _nome(src), tex, len(raw), len(diff), orig, back))
        print(f"{idx:03d} {_nome(src)} [{tex}]: {len(raw)} bytes, "
              f"{len(diff)} pixels alterados, prova OK")
    # folha de prova: original x redesenhado, 2x
    cols, tw, th = 4, 272, 560
    rows = (len(done) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for j, (idx, nome, tex, _sz, _df, orig, back) in enumerate(done):
        x, y = (j % cols) * tw, (j // cols) * th
        dr.text((x + 8, y + 4), f"{idx:03d} {tex}", fill=(0, 0, 0))
        sheet.paste(orig.render().resize((256, 256), Image.NEAREST),
                    (x + 8, y + 20))
        sheet.paste(back.render().resize((256, 256), Image.NEAREST),
                    (x + 8, y + 284))
    sheet.save(ROOT / "build" / "inventario_itens" / "_prova_itens.png")
    print(f"{len(done)} itens redesenhados em build/texturas/item/; "
          f"folha build/inventario_itens/_prova_itens.png")
    return 0



if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "autoteste":
        raise SystemExit(autoteste())
    if cmd == "inventario":
        raise SystemExit(inventario())
    if cmd == "redesenhar":
        raise SystemExit(redesenhar())
    print(__doc__)
    raise SystemExit(2)
