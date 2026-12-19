# Mapeamento técnico (2026-12-18)

## SIR0 (scr/*.fsb e etc/*.dat)
- Header de 16 bytes: magic `SIR0`, u32 em +4 = início da tabela de
  relocação/ponteiros no fim do arquivo, u32 em +8, zero em +12.
- Dados a partir do offset 16; strings terminadas em NUL, em Shift-JIS
  (texto visível em inglês ASCII + pontuação/marcadores SJIS).
- Marcador `▼` (bytes 81 A5) fecha praticamente toda fala/narração
  (15.054 ocorrências nos scripts) — é código de controle (avançar página),
  deve ser preservado na tradução. `【...】` também aparece como marcação.
- Extrator: `scripts/04_extrair_textos.py` gera `traducao/textos.tsv`
  (local apenas, nunca no GitHub) com arquivo/offset/original/traducao e
  valida ida-e-volta identidade byte a byte nos 101 arquivos.
- Escopo medido: scr/ 30.625 strings (24.519 únicas, ~157 mil palavras);
  etc/ 2.553 strings (1.442 únicas). Parte do etc/ é nome interno de
  arquivo/recurso (bg, camera, sound, page) e não deve ser traduzida;
  sysmes/item/chara/staff contêm texto visível (menus, itens, nomes, créditos).
- Pendente: provar reinserção com texto de tamanho diferente (ponteiros da
  tabela de relocação) antes da tradução em massa; até lá, tradução deve
  caber no tamanho original ou a reinserção recalcula offsets.

## Fontes etc/kanji_*.dat
- Também SIR0. Entradas a partir do offset 16 começando pelo código 0x20
  (espaço), 0x21 (!), 0x22 ("), ... cada entrada traz código, métricas de
  largura e bitmap do glifo — confirma largura variável por caractere.
- Pendente: decodificar bitmap/métricas por completo e gerar folha de prova
  para desenhar á à â ã é ê í ó ô õ ú ç nos códigos livres.
