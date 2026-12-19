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
- [ ] Texto fora dos lugares óbvios localizado

## Fase 3 — Mapeamento
- [x] Formato `scr/*.fsb` mapeado (SIR0, strings SJIS/NUL, marcador ▼) — ver docs/MAPEAMENTO.md
- [x] Formato `etc/*.dat` mapeado (SIR0; separar texto visível de nomes internos)
- [x] Extrator gerando TSV local (`scripts/04_extrair_textos.py`)
- [x] Ida-e-volta identidade OK nos 100 arquivos SIR0 (`system_obj_v.dat` não é SIR0, sem texto visível)
- [x] Reinserção com tamanho diferente provada (`scripts/05_reinserir.py --autoteste`: 42.294 substituições fictícias longa/curta, modos append e deslocar)

## Fase 4 — Build de identidade
- [~] ROM reempacotada sem alterações: arquivos internos idênticos após reextrair; teste de abertura no melonDS ainda pendente

## Fase 5 — Fonte
- [x] Fontes `kanji_*.dat` decodificadas (identidade byte a byte nas 4) + folha de prova local em `build/`
- [x] Glifos á à â ã é ê í ó ô õ ú ç (maiúsc./minúsc.) desenhados nas 4 fontes (`build/fontes/`, códigos 0x8440-0x8457)
- [x] Tabela de remapeamento registrada (docs/MAPEAMENTO.md + codificador no `05_reinserir.py`)
- [ ] Teste visual de acentos em caixa de diálogo (melonDS; inclui maiúsculas da kanji_s)

## Fase 6 — Tradução
- [ ] Menus/sistema + título com "Traduções: TheNobre"
- [ ] Scripts da história (`scr/`) — 0%
- [ ] Itens/puzzles/tutoriais/erros/créditos
- [ ] Texturas com texto redesenhadas

## Fase 7 — Validação
- [ ] Códigos de controle intactos
- [ ] Larguras de caixa respeitadas
- [ ] Sem caractere sem glifo
- [ ] Porcentagem final calculada; restos em EN/JP listados

## Fase 8 — Entrega
- [ ] Patch `.xdelta` gerado e testado em cópia limpa
- [ ] Conferência visual no melonDS (roteiro em PROCESSO.md)
- [ ] Zip final com patch + LEIA-ME.txt + RELATORIO.txt + scripts + TSVs
