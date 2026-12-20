#!/usr/bin/env python3
"""Monta a v2 da tradução PT-BR de 999 (DS): banner personalizado.

Novidade da v2 (pedido do Thiago, padrão do Avalon Code): o banner do
DS (ícone/título que o menu do console, o TWiLight Menu++ e os
flashcards mostram) passa a exibir, nos 6 slots de idioma:

    999: Nine Hours, Nine Persons,
    Nine Doors • Tradução PT-BR
    Traduções: TheNobre

A primeira linha pedida ("999: Nine Hours, Nine Persons, Nine
Doors", 41 caracteres) estoura a largura de linha que os menus
mostram sem cortar (o original usa no máximo 25); o título completo
foi então quebrado em duas linhas e a linha "Tradução PT-BR" entrou
na segunda, mantendo 3 linhas como no Avalon. Ícone original mantido.

Passos:
1. Parte do build v1 aprovado (build/999_ptbr_v1.nds, gerado por
   scripts/18_montar_final.py) e altera SÓ os 6 títulos do banner
   (UTF-16LE, slots de 128 caracteres) + o CRC16 do banner
   (banner+0x02, sobre banner+0x20..0x83F). O header da ROM não
   muda (o offset do banner é o mesmo), então o CRC16 do header
   continua válido; ele é conferido mesmo assim.
2. Prova: diff byte a byte v1 x v2 — todos os bytes alterados têm
   de estar dentro da região do banner.
3. Patch 999_ptbr_v2.xdelta contra a ROM original exata
   (CRC32 D7F85F15); aplica em cópia limpa e compara byte a byte
   com o build v2. Confere também que o patch FALHA sobre a ROM já
   traduzida (v1), ou seja: aplicar sempre sobre a ROM original.
4. Zip ~/workspace/your_files/999_ptbr_v2.zip no formato da v1:
   patch, LEIA-ME.txt e RELATORIO.txt atualizados (a partir dos da
   v1), scripts/*.py (00-19) e tabelas TSV. Sem ROM/extraídos/
   texturas.
"""
import hashlib
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "original" / "999_usa.nds"
V1 = ROOT / "build" / "999_ptbr_v1.nds"
V2 = ROOT / "build" / "999_ptbr_v2.nds"
PATCH = ROOT / "build" / "999_ptbr_v2.xdelta"
ZIP_V1 = ROOT.parent / "your_files" / "999_ptbr_v1.zip"
ZIP = ROOT.parent / "your_files" / "999_ptbr_v2.zip"

TITULO = "999: Nine Hours, Nine Persons,\nNine Doors • Tradução PT-BR\nTraduções: TheNobre"


def crc16(data: bytes) -> int:
    """CRC-16 do DS (polinômio refletido 0xA001, init 0xFFFF)."""
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc


def editar_banner(rom: bytes) -> bytes:
    d = bytearray(rom)
    boff = struct.unpack_from("<I", d, 0x68)[0]
    versao = struct.unpack_from("<H", d, boff)[0]
    assert versao == 1, f"banner versão {versao}, esperado 1"
    slot = TITULO.encode("utf-16-le")
    assert len(slot) <= 254, "título não cabe no slot de 128 caracteres"
    for i in range(6):
        ini = boff + 0x240 + i * 256
        d[ini:ini + 256] = slot + b"\x00" * (256 - len(slot))
    # CRC16 do banner v1: sobre 0x20..0x83F, guardado em +0x02.
    struct.pack_into("<H", d, boff + 2, crc16(bytes(d[boff + 0x20:boff + 0x840])))
    return bytes(d)


def conferir(rom: bytes, rotulo: str) -> None:
    boff = struct.unpack_from("<I", rom, 0x68)[0]
    crc_banner = struct.unpack_from("<H", rom, boff + 2)[0]
    assert crc_banner == crc16(rom[boff + 0x20:boff + 0x840]), f"{rotulo}: CRC do banner"
    crc_header = struct.unpack_from("<H", rom, 0x15E)[0]
    assert crc_header == crc16(rom[:0x15E]), f"{rotulo}: CRC do header"
    for i in range(6):
        t = rom[boff + 0x240 + i * 256:boff + 0x240 + (i + 1) * 256]
        assert t.decode("utf-16-le").split("\x00")[0] == TITULO, f"{rotulo}: slot {i}"


def xdelta(args, **kw):
    return subprocess.run(["xdelta3", *args], capture_output=True, text=True, **kw)


def main() -> int:
    v1 = V1.read_bytes()
    v2 = editar_banner(v1)
    conferir(v2, "v2")
    V2.write_bytes(v2)

    # Prova: só o banner mudou em relação à v1 aprovada.
    assert len(v1) == len(v2)
    boff = struct.unpack_from("<I", v1, 0x68)[0]
    alterados = [i for i in range(len(v1)) if v1[i] != v2[i]]
    fora = [i for i in alterados if not (boff <= i < boff + 0x840)]
    assert not fora, f"{len(fora)} bytes alterados fora do banner"
    print(f"banner em {boff:#x}; bytes alterados vs v1: {len(alterados)} "
          f"(todos dentro do banner {boff:#x}..{boff + 0x840:#x})")
    print("título nos 6 idiomas:\n" + TITULO)

    # Patch contra a ROM original exata + validação em cópia limpa.
    r = xdelta(["-f", "-e", "-s", str(ORIG), str(V2), str(PATCH)])
    assert r.returncode == 0, r.stderr
    aplicado = ROOT / "build" / "_v2_aplicado.nds"
    r = xdelta(["-f", "-d", "-s", str(ORIG), str(PATCH), str(aplicado)])
    assert r.returncode == 0, r.stderr
    assert aplicado.read_bytes() == v2, "patch não reproduz o build v2"
    aplicado.unlink()
    print(f"patch {PATCH.name}: {PATCH.stat().st_size} bytes; "
          "aplicado em cópia limpa reproduz a v2 byte a byte")

    # O patch tem de recusar a ROM já traduzida (v1).
    r = xdelta(["-f", "-d", "-s", str(V1), str(PATCH),
                str(ROOT / "build" / "_v2_errado.nds")])
    (ROOT / "build" / "_v2_errado.nds").unlink(missing_ok=True)
    assert r.returncode != 0, "patch aceitou a ROM v1 como base!"
    print("patch recusa a ROM já traduzida (base tem de ser a original)")

    # LEIA-ME/RELATORIO da v2 a partir dos da v1.
    with zipfile.ZipFile(ZIP_V1) as z:
        leia = z.read("LEIA-ME.txt").decode("utf-8")
        rel = z.read("RELATORIO.txt").decode("utf-8")
        tabelas = {n: z.read(n) for n in z.namelist() if n.startswith("tabelas/")}
    leia = (leia
            .replace("versão 1", "versão 2")
            .replace("999_ptbr_v1.xdelta", "999_ptbr_v2.xdelta")
            .replace("999_ptbr_v1.nds", "999_ptbr_v2.nds")
            .replace('traz o crédito "Traduções: TheNobre".',
                     'traz o crédito "Traduções: TheNobre", e o banner do\n'
                     'jogo (o nome que o menu do console/flashcard mostra)\n'
                     'também: "999: Nine Hours, Nine Persons, Nine Doors /\n'
                     'Tradução PT-BR / Traduções: TheNobre".')
            .replace("- Guarde a ROM original intacta: correções futuras (v2, v3...)\n"
                     "  serão aplicadas sempre sobre ela, nunca sobre a ROM já traduzida.",
                     "- Guarde a ROM original intacta: correções futuras (v3...)\n"
                     "  serão aplicadas sempre sobre ela, nunca sobre a ROM já\n"
                     "  traduzida (nem sobre a v1: o patch da v2 recusa outra base).\n"
                     "- Se o banner antigo continuar aparecendo no TWiLight\n"
                     "  Menu++ ou no flashcard, é cache: apague a pasta de cache\n"
                     "  de banners/ícones do menu (no TWiLight Menu++, a pasta\n"
                     "  _nds/TWiLightMenu/iconCache no cartão) e abra de novo."))
    rel = (rel
           .replace("PT-BR v1", "PT-BR v2")
           .replace("999_ptbr_v1.xdelta", "999_ptbr_v2.xdelta")
           .replace("5. Marcas e copyright (Chunsoft, Aksys) e o título do jogo na\n"
                    "   tela inicial e no banner, mantidos como no original.",
                    "5. Marcas e copyright (Chunsoft, Aksys) e o título do jogo na\n"
                    "   tela inicial, mantidos como no original. (Na v2 o banner\n"
                    "   do DS foi personalizado; ver NOVIDADE DA V2.)")
           .replace("VALIDAÇÃO FEITA",
                    "NOVIDADE DA V2\n"
                    "- Banner do DS personalizado nos 6 idiomas, no padrão do\n"
                    "  Avalon Code: \"999: Nine Hours, Nine Persons, / Nine Doors\n"
                    "  • Tradução PT-BR / Traduções: TheNobre\" (o título completo\n"
                    "  numa linha só, 41 caracteres, estouraria a largura que os\n"
                    "  menus mostram; quebrado em duas linhas). Ícone original\n"
                    "  mantido; CRC16 do banner recalculado. Em relação ao build\n"
                    "  v1 aprovado, só bytes dentro da região do banner mudaram\n"
                    "  (diff conferido pelo scripts/19_montar_v2_banner.py).\n"
                    "- Fora o banner, a v2 é idêntica à v1: mesmo texto, mesmos\n"
                    "  gráficos, mesma fonte.\n\n"
                    "VALIDAÇÃO FEITA"))
    assert "versão 2" in leia and "NOVIDADE DA V2" in rel

    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(PATCH, "999_ptbr_v2.xdelta")
        z.writestr("LEIA-ME.txt", leia)
        z.writestr("RELATORIO.txt", rel)
        for s in sorted((ROOT / "scripts").glob("*.py")):
            z.write(s, f"scripts/{s.name}")
        for nome, dados in sorted(tabelas.items()):
            z.writestr(nome, dados)
    with zipfile.ZipFile(ZIP) as z:
        nomes = z.namelist()
        assert not any(n.endswith((".nds", ".rar")) for n in nomes)
    print(f"zip {ZIP}: {ZIP.stat().st_size} bytes, {len(nomes)} arquivos")
    print("sha256 v2:", hashlib.sha256(v2).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
