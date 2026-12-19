#!/usr/bin/env python3
"""Codec AT6P + imagem SIR0 dos gráficos do 999 (DS).

AT6P é a compressão dos fundos/sprites de `bg/` (5.034 arquivos): um
código delta com códigos de comprimento variável (o decodificador é
conhecido da comunidade — plugin 999 do Tinke, de CUE/pleoNeX; aqui foi
reimplementado e o codificador é nosso). Decodificado, o conteúdo é um
SIR0 de imagem: pixels lineares 8bpp (índices de paleta), paleta de 256
cores BGR555 e, nos sprites, uma tabela de células (x, y, larg, alt em
tiles) depois da paleta. Fundos de tela cheia são 256x192.

Uso:
  10_at6p.py render <arquivo.dat> <saida.png>
  10_at6p.py autoteste [pasta]   # ida-e-volta em todos os AT6P
"""
import struct
import sys
from pathlib import Path


def decode(data: bytes) -> bytes:
    if data[:4] != b"AT6P":
        raise ValueError("sem magic AT6P")
    dec_size = struct.unpack_from("<I", data, 0x10)[0] & 0xFFFFFF
    pos = 0x14
    out = bytearray()
    if dec_size <= 4:
        return bytes(out)
    prev = -1
    code = data[pos]
    out.append(code)
    pos += 2  # literal + 1 byte pulado pelo decodificador
    flags = 0
    nbits = 0
    while len(out) < dec_size:
        while nbits < 17:
            if pos < len(data):
                flags |= data[pos] << nbits
                pos += 1
            nbits += 8
        nbit = 0
        while nbit <= 8 and not (flags >> nbit) & 1:
            nbit += 1
        if nbit > 8:
            raise ValueError("máscara de controle inválida")
        n = (1 << nbit) - 1
        n += (flags >> (nbit + 1)) & n
        if n == 1:
            out.append(prev)
            prev, code = code, prev
        else:
            if n != 0:
                prev = code
            code = (code + (n >> 1) * (1 - 2 * (n & 1))) & 0xFF
            out.append(code)
        flags >>= 2 * nbit + 1
        nbits -= 2 * nbit + 1
    return bytes(out)


def _encode_body(data: bytes) -> bytes:
    bits = []

    def emit(n):
        m = n + 1
        nbit = m.bit_length() - 1
        r = m - (1 << nbit)
        bits.extend([0] * nbit)
        bits.append(1)
        for i in range(nbit):
            bits.append((r >> i) & 1)

    def cost(n):
        return 2 * ((n + 1).bit_length() - 1) + 1

    code = data[0]
    prev = -1
    for nxt in data[1:]:
        d = (nxt - code) & 0xFF
        if d > 128:
            d -= 256
        n = 0 if d == 0 else (2 * d if d > 0 else 2 * (-d) + 1)
        if prev != -1 and nxt == prev and cost(1) < cost(n):
            emit(1)
            prev, code = code, prev
            continue
        emit(n)
        if n != 0:
            prev = code
        code = nxt
    by = bytearray()
    for i in range(0, len(bits), 8):
        b = 0
        for j, bit in enumerate(bits[i:i + 8]):
            b |= bit << j
        by.append(b)
    return bytes([data[0], 0]) + bytes(by)


def encode(data: bytes, orig_header: bytes = None) -> bytes:
    """Recodifica preservando os bytes desconhecidos do cabeçalho
    original (byte 4 e bytes 8-15) e atualizando o tamanho do arquivo
    (u24 em +5) e o tamanho decodificado (u24 em +0x10)."""
    body = _encode_body(data)
    total = 0x14 + len(body)
    hdr = bytearray(0x14)
    hdr[0:4] = b"AT6P"
    if orig_header:
        hdr[4] = orig_header[4]
        hdr[8:16] = orig_header[8:16]
    hdr[5] = total & 0xFF
    hdr[6] = (total >> 8) & 0xFF
    hdr[7] = (total >> 16) & 0xFF
    struct.pack_into("<I", hdr, 0x10, len(data) & 0xFFFFFF)
    return bytes(hdr) + body


class Sir0Image:
    """Imagem SIR0 decodificada: pixels 8bpp lineares + paleta 256."""

    def __init__(self, data: bytes):
        if data[:4] != b"SIR0":
            raise ValueError("sem magic SIR0")
        self.data = bytearray(data)
        self.sub = struct.unpack_from("<I", data, 4)[0]
        f = struct.unpack_from("<9I", data, self.sub)
        # f: x1,y1,x2,y2,0,?,pixels_off,paleta_off,fim_paleta
        self.fields = f
        self.pix_off, self.pal_off, self.pal_end = f[6], f[7], f[8]
        self.cells = []
        pos = self.pal_end
        while pos + 4 <= self.sub and data[pos:pos + 4] != b"\0\0\0\0":
            self.cells.append(tuple(data[pos:pos + 4]))
            pos += 4
        if self.cells:
            self.w = max(c[0] + c[2] for c in self.cells) * 8
            self.h = max(c[1] + c[3] for c in self.cells) * 8
        else:
            self.w, self.h = 256, 192
        self.pixels = bytearray(data[self.pix_off:self.pix_off + self.w * self.h])
        self.palette = []
        for i in range(256):
            v = struct.unpack_from("<H", data, self.pal_off + i * 2)[0]
            self.palette.append(((v & 31) << 3, ((v >> 5) & 31) << 3,
                                 ((v >> 10) & 31) << 3))

    def to_bytes(self) -> bytes:
        out = bytearray(self.data)
        out[self.pix_off:self.pix_off + len(self.pixels)] = self.pixels
        return bytes(out)

    def render(self, path):
        from PIL import Image
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        for i, b in enumerate(self.pixels):
            if b:
                img.putpixel((i % self.w, i // self.w),
                             self.palette[b] + (255,))
        img.save(path)
        return img


def load_image(path) -> Sir0Image:
    raw = Path(path).read_bytes()
    return Sir0Image(decode(raw) if raw[:4] == b"AT6P" else raw)


def save_image(img: Sir0Image, orig_path, out_path):
    """Grava a imagem editada no mesmo formato do original (AT6P se o
    original era AT6P), preservando todo o resto do arquivo."""
    raw = Path(orig_path).read_bytes()
    data = img.to_bytes()
    out = encode(data, raw) if raw[:4] == b"AT6P" else data
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(out)
    return out


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "render":
        img = load_image(sys.argv[2])
        img.render(sys.argv[3])
        print(f"{sys.argv[2]}: {img.w}x{img.h}, células={img.cells}")
        return 0
    if len(sys.argv) >= 2 and sys.argv[1] == "autoteste":
        base = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("extraido/bg")
        ok = same = total = 0
        for f in sorted(base.rglob("*.dat")):
            d = f.read_bytes()
            if d[:4] != b"AT6P":
                continue
            total += 1
            dec = decode(d)
            enc = encode(dec, d)
            if decode(enc) == dec:
                ok += 1
            if len(enc) == len(d):
                same += 1
        print(f"AT6P: {ok}/{total} ida-e-volta OK, {same} com o mesmo tamanho")
        return 0 if ok == total else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
