# 999: Nine Hours, Nine Persons, Nine Doors — Tradução PT-BR (Nintendo DS)

Projeto de tradução integral do jogo **999: Nine Hours, Nine Persons, Nine Doors**
(Nintendo DS, versão **USA**, código `NTR-BSKE-USA`) para **português do Brasil**,
seguindo o padrão definido por Thiago em `Prompt_Traducao_PTBR.txt`
(cópia adaptada em [`docs/PADRAO.md`](docs/PADRAO.md)).

- **Crédito na tela de título:** `Traduções: TheNobre`
- **Emulador de teste:** melonDS
- **Entrega:** pacote único `.zip` com patch `.xdelta` testado, `LEIA-ME.txt`,
  `RELATORIO.txt`, scripts e tabelas de tradução (TSV).
- **ROM original esperada (USA, No-Intro):**
  - CRC32: `D7F85F15`
  - SHA-1: `C6EC10D88C3E0561B1F3DC171BBAADFA5ED3CC49`
  - MD5: `6F15EB27D6724DC424ABB66264EF7468` (conferido em 2026-12-18)

> A ROM original **não** entra neste repositório (ver `.gitignore`).
> O que se distribui é só o patch `.xdelta`, aplicado sobre a cópia do próprio usuário.
> O repositório no GitHub fica **privado durante o projeto** e só recebe
> documentação, scripts e, no final, o patch. As tabelas TSV (texto original
> × tradução) e as texturas ficam só locais e vão no zip entregue ao Thiago;
> assim o repositório pode virar público no lançamento, para a comunidade
> baixar o patch, sem expor arquivo sensível nenhum.

## Como o processo funciona (resumo para leigos)

1. **Conferir a ROM** — o script `scripts/01_verificar_rom.py` calcula
   CRC32/MD5/SHA-1 e confirma se é exatamente a versão USA esperada.
2. **Extrair** — `scripts/02_extrair_rom.py` abre o `.nds` e separa todos os
   arquivos internos (scripts da história, menus, fonte, imagens) em `extraido/`.
3. **Mapear** — antes de traduzir qualquer coisa, documentamos onde cada texto
   mora, como ele é codificado e onde ficam os ponteiros (os "endereços" que
   dizem ao jogo onde cada frase começa). Nada é chutado.
4. **Prova de ida e volta** — extrair e reempacotar sem mudar nada tem que
   gerar um arquivo que o jogo aceita (build de identidade). Só depois disso
   a tradução em massa começa.
5. **Fonte** — acrescentar á à â ã é ê í ó ô õ ú ç (maiúsculas e minúsculas)
   à fonte do jogo, com largura variável, sem deixar tudo em CAIXA ALTA.
6. **Traduzir** — diálogos, menus, itens, tutoriais, sistema, mensagens de
   erro e textos desenhados em imagens, mantendo nomes próprios como no
   original e todos os códigos de controle intactos.
7. **Reinserir e validar** — recalcular ponteiros/expandir espaço quando a
   frase em português for maior, sem cortar o sentido; conferir quebras de
   linha e limites de caixa.
8. **Testar** — aplicar o patch numa cópia limpa da ROM, abrir no melonDS e
   conferir telas-chave (título com o crédito, menus, diálogo com acentos,
   inventário, puzzles, finais).
9. **Entregar** — tudo de uma vez: `.zip` com patch `.xdelta`, `LEIA-ME.txt`,
   `RELATORIO.txt`, scripts e TSVs. Correções posteriores viram v2, v3...,
   sempre no mesmo formato.

O passo a passo detalhado, com o que já se sabe da estrutura interna deste
jogo, está em [`docs/PROCESSO.md`](docs/PROCESSO.md).
O andamento é registrado em [`docs/CHECKLIST.md`](docs/CHECKLIST.md) e o
glossário de nomes/termos em [`docs/GLOSSARIO.md`](docs/GLOSSARIO.md).

## Estrutura de pastas

| Pasta | Conteúdo |
|---|---|
| `original/` | ROM `.nds` original (local apenas, fora do git) |
| `extraido/` | arquivos internos extraídos da ROM (fora do git) |
| `traducao/` | tabelas TSV (original × PT-BR) |
| `texturas/` | imagens com texto redesenhadas |
| `scripts/` | ferramentas de verificação, extração, reinserção e patch |
| `build/` | ROM traduzida gerada (fora do git) |
| `entrega/` | pacote final `.zip` (fora do git) |
| `docs/` | padrão, processo, glossário e checklist |

## Ferramentas

- Python 3 + `ndspy` (leitura/escrita do sistema de arquivos do DS) e Pillow.
  Instalar com: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
- `xdelta3` para gerar/aplicar o patch `.xdelta`.
- melonDS para teste.
