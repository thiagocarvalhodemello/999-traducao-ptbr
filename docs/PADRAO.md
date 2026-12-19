# Padrão da tradução (definido por Thiago)

Origem: `Prompt_Traducao_PTBR.txt` (2026-12-18). Adaptado apenas onde o
console muda: no DS não existe EBOOT; o executável é o `arm9.bin` (+ overlays).

## Dados do jogo

- **Nome:** Nine Hours, Nine Persons, Nine Doors (999)
- **Console:** Nintendo DS
- **Região/versão:** USA (`NTR-BSKE-USA`)
- **Formato:** `.nds`
- **Emulador de teste:** melonDS

## O que fazer

0. Projeto git para rastrear todas as mudanças + GitHub
   (`thiagocarvalhodemello/999-traducao-ptbr`), **privado durante o projeto**.
   Arquivos sensíveis nunca vão para o GitHub: a ROM, os arquivos extraídos
   e as tabelas TSV (contêm o texto original) ficam só locais — na máquina
   do Thiago e no workspace — e são entregues a ele no zip final. Assim, ao
   finalizar, o repositório pode virar público para compartilhar com a
   comunidade só o patch `.xdelta`, o LEIA-ME, o relatório, a documentação e
   os scripts, sem histórico sensível para limpar.

1. Traduzir o jogo **inteiro** para português do Brasil:
   - diálogos, menus, itens, habilidades, tutoriais, sistema
     (executável `arm9.bin`/overlays), legendas e mensagens de erro;
   - texturas com texto (título, menus, botões, telas de vitória/derrota,
     carregamento), redesenhadas no mesmo estilo do original.

2. Fonte:
   - acrescentar letras acentuadas e o ç: á à â ã é ê í ó ô õ ú ç
     (maiúsculas e minúsculas);
   - usar minúsculas, não deixar tudo em CAIXA ALTA;
   - largura variável (VWF) ou tabela de larguras, para o texto não ficar
     com espaço largo entre as letras.

3. Qualidade do texto:
   - tradução natural, fiel ao sentido e à personalidade de cada personagem;
     não resumir frases;
   - se o texto não couber, recalcular ponteiros/expandir espaço em vez de
     cortar o sentido;
   - quebra de linha correta (sem palavras cortadas no meio, sem texto
     saindo da caixa);
   - manter intactos todos os códigos de controle, variáveis e nomes de
     arquivos de voz.

4. Nomes próprios (personagens, golpes, lugares):
   - manter como no original, salvo pedido contrário.

5. Créditos:
   - colocar "Traduções: TheNobre" na tela de título.

## Entrega

- Entregar **tudo pronto de uma vez**, sem mandar por partes ou metades e
  sem pedir confirmação no meio. (As fases internas — mapeamento, prova de
  ida e volta, tradução em lotes — acontecem nos bastidores e ficam
  registradas no git/checklist; a entrega ao Thiago é única.)
- Formato: patch `.xdelta` aplicado sobre o arquivo original, testado
  (aplicar e verificar o resultado).
- Mandar em `.zip`; se ficar grande demais, dividir em `.zip.001`,
  `.zip.002` etc.
- Incluir no zip:
  - o patch `.xdelta`;
  - `LEIA-ME.txt` com o passo a passo para aplicar (xdelta UI ou
    DeltaPatcher), o nome e o CRC32/MD5 do arquivo original esperado;
  - `RELATORIO.txt` com o que foi traduzido, a porcentagem final e o que
    ficou em inglês/japonês, se ficou algo.
- Guardar os scripts e tabelas de tradução (TSV) no zip também, para
  correções futuras.

## Correções

Depois de testar, Thiago manda prints e descrição dos problemas.
Corrigir tudo e entregar uma nova versão completa (v2, v3...), sempre no
mesmo formato acima.
