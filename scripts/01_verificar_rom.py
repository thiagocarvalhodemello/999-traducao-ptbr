#!/usr/bin/env python3
"""Confere se um arquivo .nds é a ROM USA esperada do 999.

Uso: python3 scripts/01_verificar_rom.py caminho/para/jogo.nds

Calcula CRC32, MD5 e SHA-1, lê o cabeçalho do DS (título interno e código
do jogo) e compara com os valores de referência da versão USA (No-Intro).
"""
import binascii
import hashlib
import struct
import sys
from pathlib import Path

ESPERADO = {
    "crc32": "D7F85F15",
    "sha1": "C6EC10D88C3E0561B1F3DC171BBAADFA5ED3CC49",
    "game_code": "BSKE",  # NTR-BSKE-USA
}


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    caminho = Path(sys.argv[1])
    dados = caminho.read_bytes()

    crc32 = f"{binascii.crc32(dados) & 0xFFFFFFFF:08X}"
    md5 = hashlib.md5(dados).hexdigest().upper()
    sha1 = hashlib.sha1(dados).hexdigest().upper()

    titulo = dados[0x00:0x0C].split(b"\x00")[0].decode("ascii", "replace")
    game_code = dados[0x0C:0x10].decode("ascii", "replace")
    maker_code = dados[0x10:0x12].decode("ascii", "replace")
    # 0x14: tamanho da ROM declarado (128 KB << valor)
    rom_size = 128 * 1024 << dados[0x14] if len(dados) > 0x14 else 0
    # 0x80: tamanho total usado (u32)
    total_usado = struct.unpack_from("<I", dados, 0x80)[0] if len(dados) >= 0x84 else 0

    print(f"Arquivo......: {caminho.name}")
    print(f"Tamanho......: {len(dados):,} bytes ({len(dados) / 1024 / 1024:.1f} MB)")
    print(f"Título interno: {titulo!r}")
    print(f"Código do jogo: {game_code} (fabricante: {maker_code})")
    print(f"ROM declarada.: {rom_size:,} bytes; usado: {total_usado:,} bytes")
    print(f"CRC32........: {crc32}")
    print(f"MD5..........: {md5}")
    print(f"SHA-1........: {sha1}")
    print()

    ok = True
    for nome, valor in (("crc32", crc32), ("sha1", sha1), ("game_code", game_code)):
        esperado = ESPERADO[nome]
        confere = valor == esperado
        ok &= confere
        print(f"{'OK  ' if confere else 'DIFERE'} {nome}: {valor} (esperado {esperado})")

    print()
    if ok:
        print("É a ROM USA esperada. Pode seguir para a extração (02_extrair_rom.py).")
        return 0
    print("NÃO é a ROM de referência. Identificar a versão antes de continuar:")
    print("o patch .xdelta só aplica sobre o arquivo exato para o qual foi gerado.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
