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
- [x] Classificação visível × interna (`scripts/08_classificar.py`): denominador CORRIGIDO 20.633 únicas visíveis / 22.197 ocorrências (o inicial, 14.972/15.905, perdeu strings com códigos 87 52/87 53 — ver MAPEAMENTO)
- [x] Lote 1: 3.033 únicas traduzidas (20,3% do visível único) — sysmes completo, prea/preb, a01→a21; dicionário local `traducao/dicionario.tsv`, validação e reinserção append OK
- [x] Lote 2: +3.175 únicas (acumulado 6.208/14.972 = 41,5% do visível único) — a21b, a21d, a21e, a31, a31b, a31d, a32, a32b, a32d, a41, a41d, a42, a42b, a42d, abad (3.248 ocorrências); validação e reinserção append cumulativa OK
- [x] Menus/sistema restantes + título com "Traduções: TheNobre" (93 gráficos de interface redesenhados; ver MAPEAMENTO)
- [x] Lote 3: +3.133 únicas (acumulado 9.341/14.972 = 62,4% do visível único) — aed1, aed2, aed3, b11, b11b, b11d, b12, b12b, b12d, b12e, b21, b21b, b21d, b21e, b31, b31b, b31d, b32 (3.359 ocorrências); validação e reinserção append cumulativa (9.892 ocorrências) OK
- [x] Lote 4: +3.011 únicas (acumulado 12.352/14.972 = 82,5% do visível único) — b32b, b32d, bbad, bed1–bed4, c21, c21b, c21d, c21e, c31, c31b, c31d, c32, c32b, c32d, ced1 (3.172 ocorrências); validação e reinserção append cumulativa (12.969 ocorrências em 70 arquivos) OK
- [x] Lote 5: +2.620 únicas (acumulado 14.972 do denominador antigo) — m10a, m20a, m30a, m40a + etc/staff, file, item, chara, room; validação e reinserção append cumulativa OK
- [x] Correção das strings perdidas (auditoria pós-lote 5): extração/classificação/codificador/validador corrigidos (tokens ⑲/⑳, paridade de códigos); +5.661 únicas traduzidas em 14 grupos (incl. aviso de ficção e ajudas de etc/file.dat com ícones de botão) = **20.633/20.633 únicas e 22.197/22.197 ocorrências = 100% do denominador corrigido**, conferido mecanicamente; reinserção append cumulativa de todos os arquivos (22.197 ocorrências em 77 arquivos) OK; fragmentos ambíguos em traducao/correcao/revisao_grupo*.txt (locais). Resto conhecido fora do texto: "Why do I..." nos frames do vídeo movie/opening_demo_010.mods (registrar no RELATORIO)
- [x] Itens/puzzles/tutoriais/erros/créditos (etc/item, file, staff, chara, room no lote 5; sysmes no lote 1)
- [x] Texturas prioritárias redesenhadas (título+crédito, Start/Continue/menus/botões, save, mapa, calculadora, prévia — 93 arquivos, ida-e-volta provada)
- [x] Texturas restantes: +91 gráficos redesenhados (acumulado 184) — finais/endtelop/seek/file_esc 10, puzzles 65, cenário 2, itens AT5P 14; rótulos de sala do mapa/topview não existem em gráfico (máscaras; nome é texto arm9/etc já traduzido). Restante em inglês é literal de puzzle citado no texto, diegético fotográfico ou rabisco ilegível por design (ver MAPEAMENTO)

## Fase 7 — Validação
- [x] Códigos de controle intactos (paridade exata conferida no dicionário inteiro na montagem final; única exceção histórica 《》 do lote 1)
- [x] Larguras de caixa estimadas com avanços reais da fonte (páginas >4 linhas são narração longa já no original); conferência visual em jogo pendente com o Thiago
- [x] Sem caractere sem glifo (charset validado + codificação sem perda nas 20.633 entradas)
- [x] Porcentagem final: 100% do texto visível (20.633/20.633 únicas, 22.197/22.197 ocorrências) + 184 texturas + arm9; restos em EN/JP listados no RELATORIO.txt do zip final

## Fase 8 — Entrega
- [x] Patch `.xdelta` v1 gerado (1.245.371 bytes) e testado em cópia limpa: reproduz o build byte a byte
- [ ] Conferência visual no melonDS (roteiro em PROCESSO.md)
- [x] Zip final `999_ptbr_v1.zip` (2.800.679 bytes) com patch + LEIA-ME.txt + RELATORIO.txt + scripts 00–18 + tabelas TSV; sem ROM/extraídos/texturas

## Fase 9 — v2 (banner personalizado, 2026-12-20)
- [x] Banner do DS personalizado nos 6 idiomas (padrão Avalon Code): "999: Nine Hours, Nine Persons, / Nine Doors • Tradução PT-BR / Traduções: TheNobre" (título completo numa linha, 41 caracteres, estouraria a largura dos menus; quebrado em duas linhas); ícone original mantido; CRC16 do banner recalculado; header intacto (`scripts/19_montar_v2_banner.py`)
- [x] Diff v1 x v2: 464 bytes alterados, todos dentro da região do banner (títulos + CRC); ícone/paleta e header idênticos
- [x] Patch `999_ptbr_v2.xdelta` (1.245.450 bytes) contra a ROM original exata, validado em cópia limpa byte a byte; recusa a ROM já traduzida (v1) como base
- [x] Zip `999_ptbr_v2.zip` (2.804.752 bytes, 25 arquivos): patch + LEIA-ME/RELATORIO atualizados (incl. dica de limpar cache de banner do TWiLight Menu++/flashcard) + scripts 00–19 + tabelas; sem ROM/extraídos/texturas
- [ ] Conferência do Thiago: banner no melonDS/TWiLight Menu++ e boot normal; push/release só com aprovação dele

## Fase 9 — v3 (vídeos legendados, 2026-12-20)
- [x] Auditoria dos 82 vídeos MODS: só 5 têm texto queimado (abertura, prévias A/B, seekawayout, youfoundit); formato MODSN3/Mobiclip igual ao do Avalon Code (a auditoria concluiu errado que não havia áudio embutido — ver v3.1)
- [x] 5 vídeos legendados no padrão do Thiago: legenda fixa na base inferior (Liberation Sans Bold 18px, centrada, baseline a 14px da borda), amarelo queimado #FFBE00 + contorno preto, SEM tarja/caixa escura; texto EN apagado/limpo onde viável, timing por bloco conferido frame a frame (scripts 20-22; folhas de prova em build/videos_v3/)
- [x] Re-codificação Mobiclip tabelas DS (-mobiclip 2 -moflex 0, qp 18); mesmos fps/frames/dimensões; tamanhos menores que os originais nos 5
- [x] Build v3 = v2 (banner incluído) + 5 vídeos; prova arquivo a arquivo: só os 5 movie/*.mods diferem da v2, banner/arm9/arm7 idênticos (`scripts/23_montar_v3_videos.py`)
- [x] Patch `999_ptbr_v3.xdelta` (5.248.983 bytes) contra a ROM original exata, validado em cópia limpa byte a byte; recusa a ROM já traduzida (v2) como base
- [x] Zip `999_ptbr_v3.zip` (6.830.306 bytes, 29 arquivos): patch + LEIA-ME/RELATORIO v3 (resto "Why do I..." removido; resíduos de vídeo declarados) + scripts 00-23 + tabelas; sem ROM/extraídos/texturas/vídeos originais
- [ ] Conferência do Thiago em jogo: abertura sem travar e legendada, prévias, PROCURE UMA SAÍDA!/VOCÊ ACHOU, banner; push/release só com aprovação dele

## Fase 9 — v3.1 (correção do áudio dos vídeos, 2026-12-20)
- [x] Thiago testou a v3: legendas perfeitas, mas abertura SEM ÁUDIO. Causa: os MODS têm áudio embutido vx_audio (header +0x18 flag/canais, +0x1C taxa); o ffprobe do sistema não reconhece o codec, a auditoria da v3 disse "sem áudio" e a re-codificação só de frames (-an) zerou o stream nos 5 vídeos
- [x] Correção (`scripts/24_montar_v3_1_audio.py`): remux de cada vídeo legendado (vídeo em copy, legendas idênticas) com o áudio do MODS original decodificado e re-codificado pelo muxer mobipeg `-mo_audio codebook` (vx_audio); header de áudio igual ao original, mesmos frames/fps/dimensões, mesmo nº de amostras, correlação 0,965–0,991 com o áudio original
- [x] Build v3.1 = v3 + 5 vídeos com áudio; prova arquivo a arquivo: só os 5 movie/*.mods diferem da v3, banner/arm9/arm7 idênticos
- [x] Patch `999_ptbr_v3.1.xdelta` (6.578.945 bytes) contra a ROM original exata, validado em cópia limpa byte a byte; recusa a ROM já traduzida (v3) como base
- [x] Zip `999_ptbr_v3.1.zip` (8.166.366 bytes, 30 arquivos): patch + LEIA-ME/RELATORIO v3.1 + scripts 00-24 + tabelas; sem ROM/extraídos/texturas/vídeos originais
- [ ] Conferência do Thiago em jogo: abertura COM áudio + legendas, prévias e vídeos curtos com som, banner; push/release só com aprovação dele

## Fase 9 — v3.2 (vídeos sem borrões, 2026-12-20)
- [x] Thiago aprovou legendas/áudio da v3.1 e pediu deixar as palavras em inglês de fundo, com as legendas PT-BR por cima, sem os borrões de limpeza
- [x] 5 vídeos refeitos dos frames originais intactos (sem apagar/inpainting/máscara/borrão): só a legenda na base inferior (#FFBE00 + contorno preto, 18px, baseline a 14px, sem tarja), mesmos blocos/textos/timing da v3.1; painel RED volta a "VACANT" (legenda cobre o sentido) (`scripts/25_montar_v3_2_sem_borroes.py`, folhas em build/videos_v3_2/)
- [x] Áudio original embutido preservado (remux `-mo_audio codebook`): header igual ao original, mesmo nº de amostras, correlação 0,965–0,991; vídeo -mobiclip 2 -moflex 0 qp 18, mesmos frames/fps/dimensões, re-decode OK
- [x] Build v3.2 = v3.1 + 5 vídeos refeitos; prova arquivo a arquivo: só os 5 movie/*.mods diferem da v3.1, banner/arm9/arm7 idênticos
- [x] Patch `999_ptbr_v3.2.xdelta` (7.796.566 bytes) contra a ROM original exata, validado em cópia limpa byte a byte; recusa a ROM já traduzida (v3.1) como base
- [x] Zip `999_ptbr_v3.2.zip` (9.391.152 bytes, 31 arquivos): patch + LEIA-ME/RELATORIO v3.2 + scripts 00-25 + tabelas; sem ROM/extraídos/texturas/vídeos originais
- [ ] Conferência do Thiago em jogo: abertura com áudio + legendas sem borrões, prévias, curtos, banner; push/release só com aprovação dele
