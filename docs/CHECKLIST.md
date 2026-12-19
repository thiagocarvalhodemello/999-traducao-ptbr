# Checklist do projeto

## Fase 0 — Projeto
- [x] Estrutura de pastas e documentação
- [x] Scripts iniciais (verificar ROM, extrair, reempacotar)
- [x] Git local inicializado com commit inicial
- [x] GitHub conectado, repositório privado `thiagocarvalhodemello/999-traducao-ptbr` e primeiro push feito (só docs/scripts; TSVs/texturas nunca são enviados)

## Fase 1 — ROM
- [x] Receber o `.nds` USA do Thiago (5 partes .rar, juntadas e extraídas)
- [x] CRC32/MD5/SHA-1 conferidos — CRC32 `D7F85F15`, MD5 `6F15EB27D6724DC424ABB66264EF7468`, SHA-1 confere
- [x] Cabeçalho conferido (título `999HRPERDOOR`, código `BSKE`)

## Fase 2 — Extração e inventário
- [x] ROM extraída em `extraido/` (6.420 arquivos, 127.742.125 bytes)
- [x] Inventário de arquivos (`extraido/INVENTARIO.txt`): scr/ 78 .fsb, etc/ 26 arquivos, fontes kanji_*.dat, bg/cha/item/sound/movie
- [x] Texto fora dos lugares óbvios localizado (arm9 BLZ: 15 salas do mapa + "No Data" traduzidos em `scripts/13_arm9.py`; arm7/overlay sem texto visível; banner = título)

## Fase 3 — Mapeamento
- [x] Formato `scr/*.fsb` mapeado (SIR0, strings SJIS/NUL, marcador ▼) — ver docs/MAPEAMENTO.md
- [x] Formato `etc/*.dat` mapeado (SIR0; separar texto visível de nomes internos)
- [x] Extrator gerando TSV local (`scripts/04_extrair_textos.py`)
- [x] Ida-e-volta identidade OK nos 100 arquivos SIR0 (`system_obj_v.dat` não é SIR0, sem texto visível)
- [x] Reinserção com tamanho diferente provada (`scripts/05_reinserir.py --autoteste`: 42.294 substituições fictícias longa/curta, modos append e deslocar)

## Fase 4 — Build de identidade
- [x] ROM reempacotada sem alterações: arquivos internos idênticos após reextrair
- [x] Teste em jogo (melonDS, prints do Thiago 2026-12-18): boot OK com arquivos maiores, acentos aceitos e alinhados, caixas respeitadas; patch de teste aprovado

## Fase 5 — Fonte
- [x] Fontes `kanji_*.dat` decodificadas (identidade byte a byte nas 4) + folha de prova local em `build/`
- [x] Glifos á à â ã é ê í ó ô õ ú ç (maiúsc./minúsc.) desenhados nas 4 fontes (`build/fontes/`, códigos 0x8440-0x8457)
- [x] Tabela de remapeamento registrada (docs/MAPEAMENTO.md + codificador no `05_reinserir.py`)
- [x] Teste visual de acentos em caixa de diálogo (melonDS, prints do Thiago: aprovado)
- [x] Patch de teste mínimo gerado (`999_teste_ptbr.zip`: .xdelta de 29.776 bytes + LEIA-ME-TESTE.txt; 29 strings/34 ocorrências — save/sistema, abertura a01b, tutorial/exames a01, todos os acentos; tabela separada `traducao/teste.tsv`, principal intacta; montador `scripts/07_montar_teste.py`)

## Fase 6 — Tradução
- [x] Classificação visível × interna (`scripts/08_classificar.py`): 14.972 únicas visíveis / 15.905 ocorrências (denominador da cobertura)
- [x] Lote 1: 3.033 únicas traduzidas (20,3% do visível único) — sysmes completo, prea/preb, a01→a21; dicionário local `traducao/dicionario.tsv`, validação e reinserção append OK
- [x] Lote 2: +3.175 únicas (acumulado 6.208/14.972 = 41,5% do visível único) — a21b, a21d, a21e, a31, a31b, a31d, a32, a32b, a32d, a41, a41d, a42, a42b, a42d, abad (3.248 ocorrências); validação e reinserção append cumulativa OK
- [x] Menus/sistema restantes + título com "Traduções: TheNobre" (93 gráficos de interface redesenhados; ver MAPEAMENTO)
- [x] Lote 3: +3.133 únicas (acumulado 9.341/14.972 = 62,4% do visível único) — aed1, aed2, aed3, b11, b11b, b11d, b12, b12b, b12d, b12e, b21, b21b, b21d, b21e, b31, b31b, b31d, b32 (3.359 ocorrências); validação e reinserção append cumulativa (9.892 ocorrências) OK
- [x] Lote 4: +3.011 únicas (acumulado 12.352/14.972 = 82,5% do visível único) — b32b, b32d, bbad, bed1–bed4, c21, c21b, c21d, c21e, c31, c31b, c31d, c32, c32b, c32d, ced1 (3.172 ocorrências); validação e reinserção append cumulativa (12.969 ocorrências em 70 arquivos) OK
- [x] Lote 5 (final de texto): +2.620 únicas (acumulado 14.972/14.972 = **100% do visível único**; 15.905/15.905 ocorrências) — m10a, m20a, m30a, m40a + etc/staff, file, item, chara, room; validação e reinserção append cumulativa (15.905 ocorrências em 75 arquivos) OK
- [x] Itens/puzzles/tutoriais/erros/créditos (etc/item, file, staff, chara, room no lote 5; sysmes no lote 1)
- [x] Texturas prioritárias redesenhadas (título+crédito, Start/Continue/menus/botões, save, mapa, calculadora, prévia — 93 arquivos, ida-e-volta provada)
- [ ] Texturas restantes (rótulos de sala mapa/topview, mensagens de puzzle, staff/endtelop, objetos de cenário, itens AT5P)

## Fase 7 — Validação
- [ ] Códigos de controle intactos
- [ ] Larguras de caixa respeitadas
- [ ] Sem caractere sem glifo
- [ ] Porcentagem final calculada; restos em EN/JP listados

## Fase 8 — Entrega
- [ ] Patch `.xdelta` gerado e testado em cópia limpa
- [ ] Conferência visual no melonDS (roteiro em PROCESSO.md)
- [ ] Zip final com patch + LEIA-ME.txt + RELATORIO.txt + scripts + TSVs
