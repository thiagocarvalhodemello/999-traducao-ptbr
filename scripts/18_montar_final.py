#!/usr/bin/env python3
"""Monta a entrega final v1 da tradução PT-BR de 999 (DS).

Passos:
1. Preenche traducao/textos.tsv a partir de dicionario.tsv, só nas
   ocorrências classificadas visíveis (classificacao.tsv).
2. Reinserção append (05_reinserir.py) -> build/reinseridos/.
3. Junta texto + 184 texturas (build/texturas/) + fontes acentuadas
   (build/fontes/) + arm9 traduzido (build/arm9_ptbr.bin) e
   reempacota sobre a ROM original exata (03_reempacotar.py).
4. Reextrai o build e confere arquivo a arquivo contra o original:
   só os arquivos do estágio podem diferir.
5. Patch .xdelta contra a ROM original; aplica em cópia limpa e
   compara byte a byte com o build.
6. Zip final em ~/workspace/your_files/999_ptbr_v1.zip com patch,
   LEIA-ME.txt, RELATORIO.txt, scripts/*.py e tabelas TSV
   (dicionario + classificação). Sem ROM/extraídos/texturas.
"""
import csv
import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "original" / "999_usa.nds"
STAGE = ROOT / "build" / "final_arquivos"
ROM = ROOT / "build" / "999_ptbr_v1.nds"
PATCH = ROOT / "build" / "999_ptbr_v1.xdelta"
ZIP = ROOT.parent / "your_files" / "999_ptbr_v1.zip"
PY = ROOT / ".venv" / "bin" / "python"
if not PY.exists():
    PY = Path(sys.executable)

LEIA_ME = """999 - Nine Hours, Nine Persons, Nine Doors (Nintendo DS)
Tradução para português brasileiro - versão 1
Traduções: TheNobre

O QUE É
Este pacote contém um patch (.xdelta) que traduz o jogo inteiro
para PT-BR: história, diálogos, menus, itens, tutoriais, sistema,
créditos e os gráficos de interface com texto. A tela de título
traz o crédito "Traduções: TheNobre".

Você precisa da sua ROM original americana (USA) do jogo, em
formato .nds. O patch NÃO contém o jogo.

ROM ESPERADA (confira antes de aplicar)
  Região/versão: USA (NTR-BSKE-USA)
  Tamanho:        134.217.728 bytes (128 MiB)
  CRC32:          D7F85F15
  MD5:            6F15EB27D6724DC424ABB66264EF7468
  SHA-1:          C6EC10D88C3E0561B1F3DC171BBAADFA5ED3CC49

Se o CRC32/MD5 da sua ROM for diferente, o patch pode falhar ou
gerar um arquivo quebrado. Use a ROM USA exata acima.

COMO APLICAR - DeltaPatcher (recomendado)
1. Faça backup da ROM original e trabalhe numa cópia.
2. Abra o DeltaPatcher.
3. Em "Original file", escolha a ROM original (.nds).
4. Em "XDelta patch", escolha o arquivo 999_ptbr_v1.xdelta.
5. Clique em "Apply patch" e salve com um nome novo,
   por exemplo: 999_ptbr_v1.nds
6. Abra o arquivo novo no melonDS (ou no seu flashcard) e jogue.

COMO APLICAR - xdelta UI
1. Faça backup da ROM original e trabalhe numa cópia.
2. Abra o xdelta UI.
3. Em "Patch", escolha o arquivo 999_ptbr_v1.xdelta.
4. Em "Source File", escolha a ROM original (.nds).
5. Em "Output File", escolha onde salvar e o nome do arquivo novo,
   por exemplo: 999_ptbr_v1.nds
6. Clique em "Patch" e abra o arquivo novo no melonDS.

OBSERVAÇÕES
- Guarde a ROM original intacta: correções futuras (v2, v3...)
  serão aplicadas sempre sobre ela, nunca sobre a ROM já traduzida.
- Um save feito na versão em inglês pode ser usado, mas trechos já
  lidos no histórico podem continuar em inglês. Para a experiência
  completa, comece um jogo novo.
- O que ficou em inglês de propósito (senhas e códigos de puzzle
  cuja lógica usa as letras, e o texto gravado no vídeo de
  abertura) está listado no RELATORIO.txt.
- Achou um erro ou texto estranho? Mande um print da tela com a
  descrição do problema para correção na próxima versão.

Boa fuga. Não confie em ninguém... ou confie?
Traduções: TheNobre
"""

RELATORIO = """RELATÓRIO DA TRADUÇÃO - 999 (DS) PT-BR v1
Traduções: TheNobre

JOGO
Nine Hours, Nine Persons, Nine Doors (999), Nintendo DS, USA
(NTR-BSKE-USA). ROM original: 134.217.728 bytes,
CRC32 D7F85F15, MD5 6F15EB27D6724DC424ABB66264EF7468.

O QUE FOI TRADUZIDO (100% do texto visível)
- Texto do jogo: 20.633 frases únicas / 22.197 ocorrências
  traduzidas e reinseridas (história completa de todas as rotas e
  finais, diálogos, narração, exames, escolhas, menus, itens,
  arquivos/dicas, nomes de salas e personagens, mensagens de
  sistema/save e créditos completos). Conferência mecânica contra
  a classificação visível x interna: 20.633/20.633 e
  22.197/22.197, sem exceções. 512 entradas são idênticas ao
  original por serem nomes próprios, gritos, contas de raiz
  digital ou literais de puzzle (ver abaixo).
- Fonte: glifos á à â ã é ê í ó ô õ ú ç (maiúsculas e minúsculas)
  desenhados nas 4 fontes do jogo, com largura variável.
- Gráficos: 184 arquivos redesenhados em PT-BR no estilo e na
  paleta originais - tela de título com "Traduções: TheNobre",
  menus/botões (Iniciar, Continuar, Apagar dados, Memórias da
  fuga; crédito no topo da tela inferior, visível com e sem
  save existente), barra de comandos, inventário, mapa, calculadora,
  save, telas de final (FIM, FINAL RUIM, Continua...), mensagens
  e botões dos puzzles, manual Pushmaster, tela da mesa do Zero,
  feltro de bacará e itens 3D com escrita (tinta, Etanol, MOEDAS
  DO CASSINO, ABERTO, capas de livros etc.).
- Executável (arm9): 15 nomes de sala do mapa e "No Data"
  (virando "Vazio" pelo espaço do slot) traduzidos.

DECISÕES DE TRADUÇÃO
- Nomes próprios e codinomes mantidos (Junpei, Akane, June,
  Lotus, Seven, Snake, Clover, Ace, Zero, Nonary Game); June
  chama Junpei de Jumpy, como no original. Apelidos descritivos
  traduzidos (Silver vira Prata, Guy X vira Cara X, Santa Claus
  vira Papai Noel).
- Termos fixos: raiz digital, pulseira, porta numerada, convés,
  cartão-chave, gelo-9, campo morfogenético/ressonância mórfica.
- Medidas convertidas para o sistema métrico, exceto os graus
  Fahrenheit do gelo-9 e o 107 da febre, porque a lógica das
  falas depende desses números.
- Trocadilhos adaptados para o português sempre que possível.

O QUE FICOU EM INGLÊS/JAPONÊS, E POR QUÊ
1. Literais de puzzle cuja lógica depende das letras em inglês,
   citados assim no próprio texto traduzido: senhas e códigos
   (ALL-ICE, HEAD, SHELDRAKE, EMERGENCE, SCORE), LOCK/OPEN,
   FULL/HALF/SLOW/DEAD do telégrafo, Check/Enter/Clr/C/E/OK em
   teclados, cartas, Morse e bússola, e o acróstico OPEN
   HERE/BULB. Traduzir quebraria os puzzles.
2. "Why do I..." na abertura: o texto está gravado nos frames do
   vídeo de abertura (formato de vídeo do jogo), sem
   reencodificação viável com segurança. É o único texto de
   história em inglês restante.
3. Escrita diegética de cenário fotográfico: placa cursiva
   "preparation room" (pequena demais para PT legível), mostrador
   do telégrafo, relógios e placas ao fundo das cenas.
4. Rabiscos ilegíveis por design (bilhetes, prontuários, dossiê,
   lombadas de livros, partituras): no original também não se
   lê; o conteúdo é entregue pelo texto/arquivos do jogo, que
   estão traduzidos.
5. Marcas e copyright (Chunsoft, Aksys) e o título do jogo na
   tela inicial e no banner, mantidos como no original.
6. Textos internos do programa (debug, nomes de arquivo e de
   recurso, IDs de script) não são visíveis ao jogador e não
   foram alterados, para não quebrar o jogo.

VALIDAÇÃO FEITA
- Códigos de controle (avanço de página, quebra de linha, ênfase,
  espera, ícones de botão) conferidos um a um entre original e
  tradução; codificação PT-BR sem perda.
- Reinserção em modo append: nenhum byte existente muda de lugar;
  só ponteiros das frases traduzidas são atualizados.
- Gráficos: ida e volta provada nos formatos AT6P (5.034
  arquivos) e AT5P (159 itens); cada gráfico redesenhado
  reimporta com pixels/paleta idênticos ao editado.
- Patch aplicado em cópia limpa da ROM original reproduz a ROM
  traduzida byte a byte.
- Teste em jogo (melonDS) da abertura, título com crédito,
  menus e acentos aprovado durante o desenvolvimento; a
  conferência completa em jogo é o passo seguinte, e correções
  virão como v2, v3... no mesmo formato.

CONTEÚDO DO PACOTE
- 999_ptbr_v1.xdelta: o patch.
- LEIA-ME.txt: como aplicar.
- RELATORIO.txt: este arquivo.
- scripts/: programas usados (extração, classificação,
  reinserção, fontes, gráficos, montagem).
- tabelas/: dicionario.tsv (original -> tradução) e
  classificacao.tsv (visível x interna por ocorrência), para
  correções futuras.

Traduções: TheNobre
"""


def preencher_textos():
    dic = {}
    with open(ROOT / "traducao" / "dicionario.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            dic[r["original"]] = r["traducao"]
    cls = {}
    with open(ROOT / "traducao" / "classificacao.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            cls[(r["arquivo"], int(r["offset"]))] = r["classe"]
    path = ROOT / "traducao" / "textos.tsv"
    rows = list(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"))
    n = 0
    for r in rows:
        if cls.get((r["arquivo"], int(r["offset"]))) == "visivel":
            assert r["original"] in dic, r
            r["traducao"] = dic[r["original"]]
            n += 1
        else:
            r["traducao"] = ""
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["arquivo", "offset", "original",
                                          "traducao"], delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    print(f"textos.tsv preenchido: {n} ocorrências visíveis")
    return n


def main():
    preencher_textos()
    subprocess.run([str(PY), str(ROOT / "scripts" / "05_reinserir.py")],
                   check=True)

    if STAGE.exists():
        shutil.rmtree(STAGE)
    n = 0
    for src in (ROOT / "build" / "reinseridos", ROOT / "build" / "texturas"):
        for f in src.rglob("*"):
            if f.is_file():
                dest = STAGE / f.relative_to(src)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, dest)
                n += 1
    for nome in ("kanji_n.dat", "kanji_b.dat", "kanji_i.dat", "kanji_s.dat"):
        dest = STAGE / "etc" / nome
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "build" / "fontes" / nome, dest)
        n += 1
    dest = STAGE / "_sistema" / "arm9.bin"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "build" / "arm9_ptbr.bin", dest)
    n += 1
    print(f"{n} arquivos alterados em {STAGE}")

    subprocess.run([str(PY), str(ROOT / "scripts" / "03_reempacotar.py"),
                    str(ORIG), str(STAGE), str(ROM)], check=True)
    print(f"build: {ROM} ({ROM.stat().st_size:,} bytes)")

    # Reextração e conferência arquivo a arquivo contra o original.
    sys.path.insert(0, str(ROOT / ".venv" / "lib"))
    import ndspy.rom
    orig = ndspy.rom.NintendoDSRom.fromFile(str(ORIG))
    novo = ndspy.rom.NintendoDSRom.fromFile(str(ROM))
    assert len(orig.files) == len(novo.files)
    alterados, iguais = [], 0
    for i in range(len(orig.files)):
        nome = orig.filenames.filenameOf(i) or f"_sem_nome/{i:04d}.bin"
        if orig.files[i] == novo.files[i]:
            iguais += 1
            assert not (STAGE / nome).exists() or \
                (STAGE / nome).read_bytes() == orig.files[i], nome
        else:
            alterados.append(nome)
            assert (STAGE / nome).exists(), f"mudou sem estar no estágio: {nome}"
            assert (STAGE / nome).read_bytes() == novo.files[i], nome
    print(f"arquivos internos: {len(alterados)} alterados, {iguais} idênticos")
    assert orig.arm7 == novo.arm7 and orig.iconBanner == novo.iconBanner
    assert novo.arm9 == (ROOT / "build" / "arm9_ptbr.bin").read_bytes()
    print("arm9 traduzido aplicado; arm7/banner idênticos")

    subprocess.run(["xdelta3", "-f", "-e", "-s", str(ORIG), str(ROM),
                    str(PATCH)], check=True)
    check = ROOT / "build" / "999_ptbr_v1_conferencia.nds"
    subprocess.run(["xdelta3", "-f", "-d", "-s", str(ORIG), str(PATCH),
                    str(check)], check=True)
    h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert h(check) == h(ROM), "patch não reproduz o build"
    check.unlink()
    print(f"patch validado em cópia limpa: {PATCH} ({PATCH.stat().st_size:,} bytes)")

    ZIP.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(PATCH, PATCH.name)
        z.writestr("LEIA-ME.txt", LEIA_ME)
        z.writestr("RELATORIO.txt", RELATORIO)
        for s in sorted((ROOT / "scripts").glob("*.py")):
            z.write(s, f"scripts/{s.name}")
        z.write(ROOT / "traducao" / "dicionario.tsv", "tabelas/dicionario.tsv")
        z.write(ROOT / "traducao" / "classificacao.tsv",
                "tabelas/classificacao.tsv")
    print(f"zip: {ZIP} ({ZIP.stat().st_size:,} bytes)")
    with zipfile.ZipFile(ZIP) as z:
        for info in z.infolist():
            print(f"  {info.filename}  {info.file_size:,}")


if __name__ == "__main__":
    main()
