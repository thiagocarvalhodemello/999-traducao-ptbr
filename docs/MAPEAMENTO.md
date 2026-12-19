# Mapeamento técnico (2026-12-18)

## SIR0 (scr/*.fsb e etc/*.dat)
- Header de 16 bytes: magic `SIR0`, u32 em +4 = offset do subheader da
aplicação, u32 em +8 = offset da lista de relocação, zero em +12.
Corpo em [16, offset da lista); arquivo preenchido com 0xAA até
múltiplo de 16.
- Lista de relocação: deltas varint (7 bits, big-endian) dos offsets dos
campos u32 que contêm ponteiros para dentro do arquivo; termina em 0x00.
Decodificada e validada nos 100 arquivos SIR0 (78 `scr/*.fsb` +
22 `etc/*.dat`): 48.053 ponteiros, todos com campo e alvo dentro do
corpo. Recodificar a lista reproduz os bytes originais.
- Strings Shift-JIS terminadas em NUL no corpo. Marcador `▼` (81 A5)
fecha praticamente toda fala/narração (15.054 ocorrências) — código de
controle (avançar página), preservar. `` também é marcação.
- **Todas as 21.147 strings com mais de 5 caracteres** (nos arquivos
SIR0) são referenciadas por pelo menos um ponteiro relocado. As
strings sem ponteiro têm no máximo 5 caracteres (ruído de estruturas/
bytecode capturado pelo extrator, não texto visível).
- Extrator: `scripts/04_extrair_textos.py` gera `traducao/textos.tsv`
(local apenas, nunca no GitHub): scr/ 30.625 strings (24.519 únicas,
~157 mil palavras); etc/ 2.553 strings (1.442 únicas). Parte do etc/ é
nome interno de arquivo/recurso e não deve ser traduzida;
sysmes/item/chara/staff contêm texto visível.
- `etc/system_obj_v.dat` é o único arquivo de texto potencial **não
SIR0** (4.992 bytes, sem magic; parece dado gráfico/paleta). As 36
"strings" que o extrator achou nele são ruído sem espaços; nenhuma
evidência de texto visível. Não é expansível por esta rota; revisitar
na fase de texturas se algo aparecer em jogo.

## Reinserção com tamanho diferente — PROVADA (scripts/05_reinserir.py)
- Modo **append** (padrão): nenhum byte existente muda de lugar. As
strings novas vão para um pool acrescentado logo antes da lista de
relocação; atualizam-se só os valores dos ponteiros que apontavam para
a string antiga e o campo +8 do header. Bytecode, estruturas e
eventuais offsets não relocados ficam intactos por construção.
- Modo **deslocar** (experimental): substitui no lugar deslocando os
bytes seguintes e recalculando locais/valores de todos os ponteiros
relocados. Não corrige offsets não relocados, por isso não é o padrão.
- Autoteste (`05_reinserir.py --autoteste`, ~8 s): nos 100 arquivos
SIR0, identidade byte a byte nos dois modos; 42.294 substituições
fictícias (todas as strings reais, versão mais longa e mais curta)
validadas nos dois modos — ponteiros dentro do corpo, strings
substituídas exatas (incl. ▼), strings não substituídas preservadas,
lista de relocação recodificável, padding 0xAA e tamanho múltiplo de
16. No append, o prefixo original só muda no header+8 e nos campos
ponteiro das strings substituídas.
- Exemplo: `scr/a01.fsb` com 484 strings alongadas: 62.528 → 86.208
bytes (append) ou 66.400 (deslocar). O append gasta mais espaço
(mantém as strings antigas), mas a ROM tem folga e o arquivo interno
pode crescer — o reempacotamento do.nds recalcula os offsets.
- Prova de ponta a ponta: ROM de teste com as 4 fontes acentuadas + uma
fala de `a01.fsb` substituída por texto PT-BR acentuado via append,
reempacotada com `03_reempacotar.py` e reextraída: os 5 arquivos
alterados voltaram idênticos e a fala é encontrada pelo ponteiro.
(Abertura no melonDS continua pendente — é o teste que falta para
confirmar em jogo o que a estrutura já garante.)

## Fontes etc/kanji_*.dat — DECODIFICADAS (scripts/06_fonte.py)
Também SIR0. Corpo = entradas de glifo em sequência; subheader com
contagem, modo e tabela de offsets (u16, em unidades de 2 bytes a
partir do offset 16); entradas ordenadas por código; relocação com 3
ponteiros (header+4, header+8, subheader+12). Remontar a fonte original
a partir do parse reproduz o arquivo **byte a byte nas 4 fontes**.

Entrada de glifo (8 bytes de cabeçalho + bitmap):
- +0 u16 código (ASCII ou Shift-JIS big-endian)
- +2 u8 bearing esquerdo; +3 u8 topo do bitmap na célula
- +4 i8 ajuste fino; +5 u8 altura do bitmap (linhas)
- +6 u8 avanço horizontal (largura variável: tinta + ~1)
- +7 u8 altura de referência da célula
- +8 bitmap: altura linhas de u16 LE, bit0 = pixel mais à esquerda

Inventário: kanji_n/b/i com 148 glifos, kanji_s com 154 — ASCII
0x20-0x7E completo + símbolos SJIS (▼,, →, ♪, molduras 0x84A0-BE;
a kanji_s tem ainda ＡＢＬＲＸＹ e 右下左十上). Nenhum acento latino.

### Acentos PT-BR
- 24 glifos novos (áàâãéêíóôõúç + maiúsculas) nos códigos SJIS livres
**0x8440-0x8457** (bloco cirílico: ausente das fontes e sem uso nos
textos), inseridos em ordem de código. O codificador de texto do
`05_reinserir.py` já traduz os acentos para esses códigos.
- Cada glifo copia a letra-base da própria fonte e ganha o sinal no
mesmo peso; o í troca o ponto pelo acento; a cedilha vai abaixo como
descendente. Avanço recalculado (tinta + 1).
- Resultado: kanji_n 148→172 glifos (4.576→5.376 bytes), kanji_b/i
148→172 (4.432→5.184), kanji_s 154→178 (4.528→5.296). Arquivos em
`build/fontes/` e folha de prova em `build/folha_prova_fontes.png` +
`build/amostra_acentos.png` (locais; contêm glifos originais).
- Ressalva: nas maiúsculas da kanji_s o topo é 0 (sem espaço acima), o
sinal empurra a base 2px para baixo. Conferir no teste visual em jogo
e, se incomodar, redesenhar essas maiúsculas comprimidas.
- Pendente: confirmar em jogo (melonDS) que o parser de texto aceita os
códigos 0x8440+ e que os acentos alinham nas caixas de diálogo.

## Classificação visível × interna (scripts/08_classificar.py, 2026-12-18)

De 33.178 ocorrências / 25.824 únicas extraídas:
- **Visíveis: 15.905 ocorrências / 14.972 únicas** — é o denominador da
  cobertura da tradução.
- Internas: 17.273 ocorrências / 10.869 únicas — não traduzir, não contam.

Critérios: arquivos de recurso/debug/fonte inteiros são internos
(etc/bg, camera, debug*, frame, kanji_*, minigame, movie, novel, pose,
sound, system_obj*; scr/debug, scr/test*). IDs/rótulos começando com
$ : ? ~ @ &, nomes de arquivo, funções CamelCase do script, japonês sem
letras ASCII (rótulos de cena/recurso; o texto visível da versão USA é em
inglês) e ruído de bytecode são internos. Em scr/, visível é o que termina
com ▼ (15.023 ocorrências: fala/narração/exame) mais as escolhas de menu
sem ▼ (78). Em etc/, visíveis: sysmes (60, mensagens de save/sistema),
file (137, arquivos/dicas), item (149, nomes em inglês), staff (420,
créditos), room (16, salas) e chara (22, nomes). A tabela por string fica
em traducao/classificacao.tsv (local). Ressalva: texto em texturas e no
executável/arm9 é frente separada, fora desta contagem.

## Ordem das strings e contexto (lote 3)
- Dentro de cada .fsb, as strings visíveis estão armazenadas em ordem praticamente alfabética por offset; vizinhas por offset NÃO são vizinhas de cena. Para contexto real seria preciso reconstruir a ordem de execução do bytecode (sequência de ponteiros referenciados), ainda não mapeada. Até lá: traduzir autossuficiente e listar fragmentos ambíguos para revisão.

## Gráficos: AT6P + imagem SIR0 (texturas, 2026-12-18)

- `bg/` tem 5.034 arquivos `.dat` **AT6P** (compressão delta com códigos
  de comprimento variável; decodificador conhecido da comunidade —
  plugin 999 do Tinke, de CUE/pleoNeX) e 66 SIR0 (`action.fld/fsb` dos
  minigames). Não há NCGR/NCLR/NSCR: é formato próprio da Chunsoft.
- Decodificado, o AT6P é um **SIR0 de imagem**: subheader com
  (x1,y1,x2,y2,0,?,offset_pixels,offset_paleta,fim_paleta), pixels
  **lineares 8bpp** (índices; 0 = transparente nos sprites), paleta de
  256 cores BGR555 (512 bytes) e, nos sprites/botões, tabela de
  células (x,y,larg,alt em tiles, terminada em 0) depois da paleta —
  as dimensões saem das células; fundos de tela cheia são 256×192.
- **Codificador AT6P nosso** (`scripts/10_at6p.py`): inverte os deltas
  escolhendo o código mais curto (incl. o caso especial de troca com o
  byte anterior), preserva os bytes desconhecidos do cabeçalho (byte 4
  e bytes 8–15) e atualiza os tamanhos (u24 em +5 e +0x10).
  **Prova: ida-e-volta nos 5.034 arquivos — decodificar(recodificar)
  idêntico e mesmo tamanho em todos.**
- Inventário com texto: menus/botões em `bg/minigame/{start,save,file,
  escape,novel,room,item,preview}` (171), calculadora (41), mapa (48,
  incl. 24 rótulos de sala), puzzles (745 em 32 pastas; texto em
  icon_quit/reset, mensagens de erro/abertura), salas de exploração
  `bg/a01..c32` (3.143; dezenas com escrita — bilhetes, placas,
  monitores), `bg/novel` (831; 682 fundos fotográficos + finais,
  staff 22, file_esc 16, endtelop), `bg/topview` (45), `cha/` (274,
  personagens, sem texto), `item/` (159 AT5P `.b3d` + 148 SIR0; ~30
  itens com escrita na textura), `movie/` (82 MODS; vídeo, sem
  redesenho viável), `sprite/`+`ssq/` (alerta/ícone; `seek_a_way_out`
  é cartão de título). Não há tela de carregamento; o equivalente é
  `save_move_00..07`. Nomes de arquivo japoneses são recuperáveis:
  bytes SJIS gravados como U+0080–U+00FF; `bytes(ord(c) for c in
  nome).decode('cp932')`.
- Redesenho (`scripts/11_texturas.py`, saída local `build/texturas/`):
  apaga o texto por interpolação do fundo, desenha o PT-BR no mesmo
  estilo (branco/contorno preto; ciano `_p`; cinza `_d`), quantiza
  para a paleta original e recodifica. **93 gráficos de interface**
  redesenhados e conferidos por ida-e-volta (pixels/paleta/células).
  Título: "Traduções: TheNobre" na tela inferior (`bg_sub`), acima do
  copyright. Restam para a entrega final: rótulos de sala do
  mapa/topview, mensagens de puzzle, staff/endtelop/file_esc,
  objetos de cenário com escrita e texturas de item (AT5P).

## Executável (arm9/arm7/overlay/banner, 2026-12-18)

- `arm9.bin` (432.448 bytes) é **BLZ-comprimido** (724.920 descomprimido).
  Texto visível fora dos SIR0: **15 nomes de sala do mapa + "No Data"**
  (offsets 624248 e 626920–627624 no descomprimido). O resto são IDs de
  script (`$PASS_MAP_*`, funções), nomes de arquivo/classe, debug e SDK
  (Mobiclip). `arm7.bin` e `_sem_nome/0000.bin` (overlay, 4.612 bytes)
  não têm texto visível; banner só tem o título do jogo (mantido).
- Tradução conservadora (`scripts/13_arm9.py`): cada string PT cabe no
  slot original (sem mover bytes; acentos nos códigos 0x8440+ da fonte),
  recompressão BLZ via ndspy (432.448→432.464), diff de 209 bytes só
  dentro dos 16 slots. Limites de slot forçaram abreviações:
  "No Data"→"Vazio", "laboratory"→"laboratorio" (sem acento),
  "2nd/1st class cabin"→"cabines 2a/1a cl.". Conferir em jogo se o
  mapa renderiza os acentos do arm9 com a fonte acentuada.
- Ambíguo: `Yes`/`No` ×9 no arm9 podem ser texto ou nome interno de
  objeto — não traduzidos; resolver com print da tela inicial/save.
- Recompressão BLZ com `isArm9=True` (preserva prefixo de 0x4000/
  secure area) + `compressed_static_end` atualizado (0xBB0).
