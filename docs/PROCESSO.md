# Processo de tradução — passo a passo

Documento vivo: cada fase é registrada aqui conforme é executada, com o que
foi descoberto e como foi validado. Escrito para quem é leigo acompanhar,
sem esconder os detalhes técnicos de quem for reproduzir.

## O que já se sabe deste jogo (pesquisa prévia, 2026-12-18)

Fontes: tópicos de romhacking do GBAtemp sobre o 999 e a ficha da tradução
árabe já existente (que prova que o jogo é traduzível de ponta a ponta).

- A ROM USA de referência (No-Intro) tem **CRC32 `D7F85F15`** e
  **SHA-1 `C6EC10D88C3E0561B1F3DC171BBAADFA5ED3CC49`**. É sobre ela que o
  patch `.xdelta` será gerado.
- O texto **não é comprimido** e fica em arquivos comuns dentro da ROM:
  - pasta **`scr/`** — muitos arquivos `.fsb` com o texto do jogo
    (diálogos/narração das seções Novel e Escape);
  - pasta **`etc/`** — arquivos `.dat` com menus, créditos e mensagens de
    sistema (ex.: `etc/sysmes.dat`).
- A codificação do texto é **Shift-JIS** (padrão japonês que também cobre o
  ASCII do inglês). Isso importa para os acentos: á, ç etc. **não existem**
  no Shift-JIS, então a solução é remapear códigos livres/não usados para os
  novos glifos desenhados na fonte, com uma tabela de conversão própria nos
  scripts de extração/reinserção.
- Nos `.fsb`, relatos indicam que **o texto vem primeiro e os ponteiros
  depois** (o inverso do usual). Isso será confirmado no mapeamento, arquivo
  a arquivo, antes de qualquer tradução.
- A fonte fica em **`Kanji_n.dat`**, em formato próprio: cada glifo tem
  cabeçalho com código do caractere, posição, altura e **largura própria** —
  ou seja, o jogo já desenha com largura variável (VWF); nosso trabalho é
  desenhar os glifos acentuados no mesmo estilo e registrar as larguras.
- Parte dos gráficos usa um formato chamado **`at6p`**, relatado como
  criptografado/comprimido a ponto de a tradução árabe não ter traduzido
  esses gráficos. As texturas com texto serão inventariadas: o que estiver
  em formato editável é redesenhado; se algo estiver preso no `at6p`, isso é
  investigado (e, no pior caso, reportado no `RELATORIO.txt`, nunca escondido).
- É um jogo **muito** textual (visual novel; estimativas de fãs falam em
  ~250 mil palavras em inglês). A tradução será feita em lotes internos com
  validação contínua, mas a **entrega é única e completa**, conforme o padrão.

## Fases

### Fase 0 — Projeto e versionamento ✅ (2026-12-18)

- [x] Estrutura de pastas, documentação e scripts iniciais criados.
- [x] Repositório git local inicializado (commit inicial).
- [x] GitHub: conta conectada, repositório **privado** criado e primeiro
      push feito (a ROM e os arquivos extraídos ficam fora do git).

### Fase 1 — Receber e conferir a ROM

1. Thiago envia o arquivo `.nds` (versão USA). A ROM tem 128 MB (98 MB
   compactada), acima do limite de anexo do chat (~25 MB por arquivo), e esse
   limite não pode ser aumentado. Rotas combinadas, nesta ordem de preferência:
   - **dividir em partes de 20 MB** (7-Zip/WinRAR: "Split to volumes") e
     enviar as partes `.zip.001`, `.zip.002`... aqui no chat — são 5 partes;
     eu junto com `scripts/00_juntar_partes.py` e o hash confirma a junção;
   - ou subir o `.zip` no Google Drive conectado e me dizer o nome do arquivo.
2. Rodar `scripts/01_verificar_rom.py <arquivo.nds>`:
   - calcula CRC32, MD5 e SHA-1;
   - lê o cabeçalho (título interno, código do jogo — esperado `BSKE`);
   - compara com os valores de referência acima.
3. Se os hashes não baterem, paramos e identificamos qual versão é, antes de
   qualquer trabalho — patch gerado sobre a ROM errada não aplica na certa.

### Fase 2 — Extração e inventário

1. `scripts/02_extrair_rom.py` separa todos os arquivos internos em
   `extraido/` (usando `ndspy`, que entende o sistema de arquivos do DS).
2. Inventário completo: quantos arquivos, tamanhos, extensões; onde estão
   `scr/*.fsb`, `etc/*.dat`, `Kanji_n.dat`, imagens e o `arm9.bin`/overlays.
3. Busca por texto fora dos lugares óbvios (executável, overlays, banner),
   para nada ficar em inglês por esquecimento.

### Fase 3 — Mapeamento dos formatos (sem chutar)

Para cada tipo de arquivo com texto:

1. Entender a estrutura: onde o texto começa/termina, como as frases são
   separadas, quais são os códigos de controle (quebra de linha, espera de
   botão, nome do personagem, cor etc.) e onde ficam os ponteiros.
2. Escrever o extrator que gera a tabela **TSV** (`arquivo`, `índice`,
   `original`, `tradução`, `limites/observações`).
3. **Prova de ida e volta:** reinserir o texto original sem mudar nada e
   conferir que o arquivo reconstruído é equivalente (idealmente idêntico
   byte a byte). Formato que não passa nesse teste fica isolado e reportado,
   não é traduzido "no escuro".

### Fase 4 — Build de identidade (reempacotar sem traduzir)

1. Reempacotar a ROM com os arquivos originais (`scripts/03_reempacotar.py`).
2. Conferir que o jogo abre e roda (melonDS) a partir da ROM reempacotada.
   Isso prova que sabemos remontar o `.nds` antes de mexer no conteúdo.
   (O arquivo reempacotado pode não ser idêntico byte a byte ao original —
   o DS guarda offsets que mudam —, mas tem que funcionar igual.)

### Fase 5 — Fonte com acentos

1. Decodificar `Kanji_n.dat`: listar glifos, códigos e larguras; renderizar
   uma folha de prova (PNG) da fonte atual.
2. Desenhar á à â ã é ê í ó ô õ ú ç + maiúsculas no mesmo estilo/peso,
   reaproveitando as letras-base existentes e acrescentando os sinais.
3. Remapear códigos livres do Shift-JIS para os novos glifos e registrar a
   tabela de conversão usada pelos scripts (o texto traduzido é escrito em
   UTF-8 nos TSVs e convertido na reinserção).
4. Teste visual: frase com todos os acentos numa caixa de diálogo real,
   conferindo largura variável e alinhamento.

### Fase 6 — Tradução

Ordem interna (a entrega continua sendo única):

1. Menus/sistema (`etc/`, executável) e tela de título com
   **"Traduções: TheNobre"**.
2. Scripts da história (`scr/*.fsb`), em ordem, com glossário de nomes e
   termos recorrentes (`docs/GLOSSARIO.md`) para consistência.
3. Itens, descrições de puzzles, tutoriais, mensagens de erro, créditos.
4. Texturas com texto redesenhadas no estilo original (`texturas/`).

Regras (do padrão): natural e fiel, sem resumir; nomes próprios mantidos;
códigos de controle e variáveis intactos; quebra de linha respeitando a
largura real da caixa (medida em pixels com as larguras da fonte, não em
"número de caracteres"); se não couber, expandir/recalcular ponteiros.

### Fase 7 — Reinserção e validação automática

1. Reinserir todas as tabelas, recalculando ponteiros e tamanhos.
2. Validações por script:
   - nenhum código de controle perdido/alterado;
   - nenhuma linha estourando a largura da caixa;
   - nenhum caractere sem glifo na fonte;
   - contagem de strings traduzidas × total (porcentagem do relatório);
   - busca por texto em inglês/japonês restante nos arquivos traduzidos.

### Fase 8 — Patch e teste final

1. Gerar `999_PTBR.xdelta` (original → traduzida) com `xdelta3`.
2. **Testar o patch de verdade:** aplicar numa cópia limpa da ROM original,
   conferir o hash do resultado e abrir no melonDS.
3. Roteiro de conferência visual: título (com crédito), menus, início do
   jogo (diálogo + narração com acentos), inventário/itens, uma sala de
   puzzle, tela de save/load, créditos.
4. Montar o `.zip` final: patch, `LEIA-ME.txt` (como aplicar com xdelta UI
   ou DeltaPatcher + nome/CRC32/MD5 da ROM esperada), `RELATORIO.txt`
   (o que foi traduzido, porcentagem, o que ficou sem traduzir se houver),
   scripts e TSVs.

### Fase 9 — Correções (v2, v3...)

Thiago testa no melonDS e manda prints + descrição. Cada correção entra no
git, gera nova versão completa no mesmo formato e o `RELATORIO.txt` é
atualizado com o histórico de versões.

## Registro de execução

| Data | Fase | O que foi feito |
|---|---|---|
| 2026-12-18 | 0 | Pesquisa prévia da estrutura do jogo; projeto criado e documentado; scripts de verificação/extração/reempacotamento prontos; git local iniciado. Aguardando a ROM `.nds` USA e a conexão do GitHub. |
| 2026-12-18 | 1 | ROM do Thiago tem 128 MB (98 MB em zip), acima do limite de anexo do chat, que não pode ser aumentado. Criado `scripts/00_juntar_partes.py` (testado) para receber o zip dividido em partes de 20 MB; alternativa: Google Drive. |
| 2026-12-18 | 1–2, 4 | ROM recebida em 5 partes .rar, extraída (128 MiB) e conferida: CRC32/MD5/SHA-1 e código BSKE batem com a referência USA. Extração completa: 6.420 arquivos; `scr/` tem 78 `.fsb` (2,4 MB) e `etc/` 26 arquivos (208 KB), incluindo 4 fontes `kanji_*.dat` de ~4,5 KB cada. Arquivos de script começam com o contêiner `SIR0` (Chunsoft). Estimativa bruta por strings: ~49 mil strings prováveis de texto, ~218 mil palavras em scr+etc (inclui IDs/rótulos). Build de identidade reempacotado: reextração idêntica arquivo a arquivo; abertura no melonDS pendente. |
| 2026-12-18 | 0 | GitHub conectado; repositório `thiagocarvalhodemello/999-traducao-ptbr` criado. Decisão do Thiago: privado até finalizar; arquivos sensíveis (ROM, extraídos, TSVs com texto original, texturas) ficam só locais e nunca entram no GitHub — assim, no lançamento, o repositório vira público só com patch, LEIA-ME, relatório, documentação e scripts para a comunidade. `.gitignore` reforçado para TSVs/texturas. |
| 2026-12-18 | 0 | Repositório tornado privado pelo Thiago e primeiro push realizado (17 arquivos: documentação e scripts). Acesso e conteúdo conferidos no GitHub após o envio. |
| 2026-12-18 | 3, 5 | Prova técnica antes da tradução em massa: lista de relocação SIR0 decodificada (48.053 ponteiros em 100 arquivos; todas as strings reais têm ponteiro). Reinseridor `scripts/05_reinserir.py` (append padrão + deslocar experimental) validado com 42.294 substituições fictícias longa/curta e identidade byte a byte. Fontes `kanji_*.dat` decodificadas (identidade byte a byte nas 4) e 24 glifos acentuados desenhados nos códigos livres 0x8440-0x8457 (`scripts/06_fonte.py`, folha de prova local). ROM de teste com fontes+fala acentuada reempacotada e reextraída idêntica. Falta só o teste em jogo no melonDS. |
| 2026-12-18 | 5–6 (teste) | Patch de teste mínimo montado para o Thiago validar no melonDS antes da tradução em massa: 29 strings únicas (34 ocorrências) em tabela separada `traducao/teste.tsv` (principal intacta) — mensagens de save de `etc/sysmes.dat`, abertura narrativa de `scr/a01b.fsb` e tutorial/exames da primeira sala de `scr/a01.fsb`, com todos os acentos áàâãéêíóôõúç e marcadores ▼ preservados. Reinserção append (`scripts/07_montar_teste.py`) + 4 fontes acentuadas, reempacotado em `build/999_teste.nds`. Patch xdelta (binário xdelta3 do sistema; o módulo Python `xdelta3` 0.0.5 está quebrado no Python 3.12) de 29.776 bytes, validado aplicando em cópia limpa da ROM original: resultado idêntico byte a byte à ROM de teste (SHA-1 `85c550ca…`) e arquivos alterados conferidos dentro da ROM aplicada. Entregue em `~/workspace/your_files/999_teste_ptbr.zip` (32.257 bytes) com `LEIA-ME-TESTE.txt`; sem ROM e sem TSV no zip. Aguardando prints do Thiago (boot, save, diálogos com acentos, largura/alinhamento das caixas). |
| 2026-12-18 | 4–5 | Thiago testou o patch mínimo no melonDS e mandou 7 prints: boot normal, mensagens de save e narração em PT-BR com acentos alinhados e dentro das caixas, marcador ▼ funcionando. Telas ainda em inglês nos prints (Start, No Data, Saving..., aviso de ficção) são strings/texturas fora do conjunto de teste e entram na tradução completa. Prova técnica encerrada; começa a tradução em massa em lotes internos. |
| 2026-12-18 | 6 (lote 1) | Classificação visível×interna (`scripts/08_classificar.py`): 14.972 únicas visíveis / 15.905 ocorrências de 25.824 únicas extraídas; internas (IDs, funções, japonês de recurso, debug) fora da cobertura. Lote 1 traduzido em 7 grupos por arquivo: sysmes completo + prea/preb + a01, a01b, a01d, a01e, a11, a11b, a11d, a12, a12b, a12d, a12e, a21 = 3.033 únicas (20,3% do visível único; 3.237 ocorrências com reuso do dicionário). Dicionário local `traducao/dicionario.tsv` criado (reaproveita o teste); conflitos entre grupos harmonizados. Validação (`scripts/09_validar_lote.py`): paridade ▼/【】, charset, codificação sem perda; 6 páginas acima de ~4 linhas já eram longas no original (narração). Reinserção append de todos os arquivos afetados OK. Sem push (TSVs nunca vão ao GitHub). |
| 2026-12-18 | 6 (lote 2) | Lote 2 traduzido em 8 grupos: a21b, a21d, a21e, a31, a31b, a31d, a32, a32b, a32d, a41, a41d, a42, a42b, a42d, abad = 3.175 únicas novas (3.248 ocorrências; acumulado 6.208/14.972 = 41,5% do visível único). Harmonizações entre grupos: aposentos do capitão, sala dos chuveiros, roda do leme, puzzle=quebra-cabeça, Memory of Escape (nome do modo). Validação (`09_validar_lote.py`, charset ampliado p/ 《》 e espaço ideográfico preservados do original): paridade ▼/【】, charset e codificação sem perda OK; 10 páginas acima de ~960px, todas já longas no original (narração; PT até +19% na maior). Reinserção append cumulativa OK (6.714 ocorrências em 62 arquivos). Sem push. Próximo lote sugerido: aed1→b32 (~3,1 mil únicas). |
| 2026-12-18 | 6 (lote 3) | Lote 3 traduzido em 8 grupos: aed1→b32 = 3.133 únicas novas (acumulado 9.341/14.972 = 62,4% do visível único; 3.359 ocorrências nos arquivos). Entradas geradas em ordem de arquivo/offset com vizinhas, mas constatado que a ordem de armazenamento das strings dentro de cada .fsb é praticamente alfabética — as vizinhas NÃO são de cena; fragmentos ambíguos (159) foram traduzidos neutros e listados em traducao/lote3/revisao_grupo*.txt para revisão com a cena montada. Harmonizações: morphic fieldset = conjunto de campos mórficos; sala de máquinas a vapor; ordinais por extenso e travessão como -- (ª/º/— sem glifo); ♪/― liberados no validador (glifo nas fontes n/b/i e uso no original). Validação 09 OK (13 páginas >4 linhas, narração longa já no original) e reinserção append cumulativa de 9.892 ocorrências em 69 arquivos OK. Sem push. |
| 2026-12-18 | 6 (lote 4) | Lote 4 traduzido em 8 grupos: b32b→ced1 = 3.011 únicas novas (acumulado 12.352/14.972 = 82,5% do visível único; 3.172 ocorrências nos arquivos). Harmonizações: Guy X=Cara X, Kanny mantido, chave do Sol, EMERGENCE mantido (lógica das letras), keypad=teclado numérico, grande sala do hospital (incl. retroativo), alça para o handle que migra gaveta/torneira/chave de fenda, 107 graus mantido sem conversão. Fragmentos ambíguos (~315) listados em traducao/lote4/revisao_grupo*.txt (locais). Validação 09 OK (19 páginas >4 linhas no dicionário, narração longa já no original) e reinserção append cumulativa de 12.969 ocorrências em 70 arquivos OK. Sem push. Resta o lote final de texto: m10a–m40a + etc/ restante = 2.620 únicas. |
| 2026-12-18 | 6 (lote 5, final de texto) | Lote 5 traduzido em 10 grupos: m10a, m20a, m30a, m40a + etc/staff (créditos: cargos traduzidos, 112 nomes próprios idênticos), file, item, chara, room = 2.620 únicas novas. **Cobertura de texto visível: 14.972/14.972 únicas e 15.905/15.905 ocorrências = 100%**, conferido mecanicamente contra a classificação, sem exceções (179 entradas do dicionário são idênticas ao original por serem nomes próprios, gritos ou literais de puzzle). Validação (`09_validar_lote.py`, charset ampliado p/ ■, glifo só na kanji_s e uso do original nas dicas): paridade ▼/【】/《》/♪, charset e codificação sem perda OK; 20 páginas acima de ~4 linhas no dicionário inteiro, narração longa já no original. Reinserção append cumulativa de TODOS os arquivos: 15.905 ocorrências visíveis em 75 arquivos OK (ocorrências internas por coincidência de texto, ex. nomes de sala em etc/camera.dat, NÃO são alteradas). Fragmentos ambíguos listados em traducao/lote5/revisao_grupo*.txt (locais). Sem push. Restam fora do texto: texturas com texto (título com "Traduções: TheNobre", Start/No Data/menus), executável arm9/overlays e a revisão em cena dos fragmentos. |
| 2026-12-18 | 6 (texturas) | Formato gráfico decifrado: `bg/` = 5.034 AT6P (delta; decodificador da comunidade) contendo SIR0 de imagem (pixels lineares 8bpp + paleta BGR555 256 + células nos sprites). Codificador AT6P próprio (`scripts/10_at6p.py`) com ida-e-volta provada nos 5.034 arquivos (mesmo tamanho). Inventário completo de gráficos com texto (menus 171, mapa 48, puzzles 745, salas 3.143, novel 831, cha 274 sem texto, item 307, movie 82 MODS). Redesenhados 93 gráficos de interface em PT-BR (`scripts/11_texturas.py`, locais em `build/texturas/`): título com "Traduções: TheNobre", Iniciar/Continuar/Apagar dados/Memórias da fuga/Prévia, barra calc./arq./mapa/menu/salvar, Buscar/Voltar/Combinar, convéses do mapa + instrução, calculadora RAIZ DIGITAL/LIMPAR/ERRO, prévia A/B, dados salvos. ROM de teste 2 montada (`scripts/12_montar_teste2.py`): texto 100% + fontes + texturas, 172 arquivos alterados conferidos por reextração, patch xdelta validado em cópia limpa, zip `999_teste2_ptbr.zip` só com patch + LEIA-ME-TESTE2.txt. Sem push; texturas/PNGs locais. |
| 2026-12-18 | 6 (executável) | Varredura arm9/arm7/overlay/banner: arm9 é BLZ-comprimido e guarda 15 nomes de sala do mapa + "No Data" visíveis; resto é ID/debug/SDK. Tradução nos slots originais (`scripts/13_arm9.py`, diff só nos 16 slots, recompressão BLZ conferida) incluída na ROM de teste 2 (patch regenerado: 801.216 bytes; zip 802.371). |
| 2026-12-18 | 6 (texturas restantes) | Fechadas as texturas com texto em 4 frentes: mapa/finais 10 (rótulos de sala não existem em gráfico — máscaras; nome é texto já traduzido; endtelop/seek/file_esc/file_blank redesenhados), puzzles 65 (Voltar/Reiniciar/ERRO/manual Pushmaster; LOCK/OPEN e afins mantidos por serem citados no texto), cenário 2 de ~35 com escrita (resto literal de puzzle, diegético ou rabisco ilegível por design) e itens AT5P 14. AT5PX decodificado (compressão PX tipo AT4PX/PKDPX, SIR0 3D v102, textura 128×128) com codificador próprio e ida-e-volta/mesmo tamanho nos 159 .b3d. Total acumulado: 184 gráficos redesenhados, todos com prova de reimportação e folhas de prova locais. Sem push; PNGs/texturas locais. Restam: teste 2 do Thiago no melonDS, revisão em cena dos fragmentos e entrega final (patch+zip). |
| 2026-12-18 | 6 (correção) | Auditoria pós-lote 5 (prints do Thiago: aviso de ficção em inglês): a extração descartava chunks com 87 52 (quebra interna) / 87 53 (código f/w/B/K/C/S/n/N/Z) e falas curtas com ▼ — os "100%" eram 72,6% do real. Correção em 04 (tokens ⑲/⑳, filtro relaxado; diff 0 removidas/0 alteradas, +7.154 ocorrências), 08 (⑳C5│=debug interno; denominador corrigido 20.633 únicas/22.197 ocorrências), 05 (tokens de volta p/ 87 52/87 53/84 A0, ida-e-volta byte a byte nas perdidas) e 09 (paridade exata de todos os códigos). +5.661 únicas traduzidas em 14 grupos harmonizados pelo glossário (aviso de ficção, ajudas file.dat com ⑳B?, ênfases sobre o termo traduzido, quebras ⑲ em ponto equivalente); validação 09 OK (43 páginas >4 linhas no dicionário, narração longa já no original; 512 entradas idênticas = nomes/gritos/contas/literais). Cobertura conferida mecanicamente: 20.633/20.633 únicas e 22.197/22.197 ocorrências. Reinserção append cumulativa de todos os arquivos OK (77 arquivos; internas por coincidência não alteradas). Fragmentos ambíguos em traducao/correcao/revisao_grupo*.txt (locais). "Why do I..." é frame do vídeo opening_demo_010.mods — sem reencodificação, vai ao RELATORIO. Sem push. |
| 2026-12-18 | 7–8 (montagem final v1) | Revisão de consistência final sobre o dicionário (20.633 entradas): 60 ajustes — glossário (sala de operação, sala de comunicações, portinhola, cercado dos coelhos, encaixe, leitor de cartão, quebra-cabeças, aposentos do capitão, alça, convés minúsculo, ordinais por extenso), mecânicos (`<redacted>` literal removido, decimais com vírgula, espaço inicial dos Planos, parênteses sobrando), fragmentos resolvidos pela trama (June: "Obrigada, Jumpy"; boneco Pra-Você) e uniformização do bilhete/dedução do cofre (bilhete em PT com truth/gone/sinister hand entre parênteses; glosa de gone = "se foi" em toda a dedução). Paridade de códigos e codificação conferidas no dicionário inteiro: 0 problemas. Crédito do título reposicionado: com save existente, os 3 botões (Continuar/Iniciar/Apagar dados) cobriam "Traduções: TheNobre" em cy=150 (print do Thiago); movido para o topo da tela inferior (cy=20, tamanho 12), conferido renderizado nos layouts de 1 e 3 botões, prova de reimportação mantida. Build final (`scripts/18_montar_final.py`): texto append (22.197 ocorrências visíveis em 77 arquivos) + 184 texturas + 4 fontes + arm9 sobre a ROM original exata; reextração conferida arquivo a arquivo (265 arquivos internos alterados + arm9; 6.155 idênticos; arm7/banner idênticos). Patch `999_ptbr_v1.xdelta` (1.245.371 bytes) aplicado em cópia limpa reproduz o build byte a byte. Zip final `~/workspace/your_files/999_ptbr_v1.zip` (2.800.679 bytes): patch + LEIA-ME.txt + RELATORIO.txt + scripts 00–18 + tabelas (dicionario/classificacao); sem ROM, extraídos ou texturas. Sem push. Resta a conferência em jogo do Thiago (roteiro no relatório da entrega) e correções v2 a partir dos prints. |
