# Leis do Brasil: legislação brasileira para IA jurídica

Acervo aberto de legislação federal brasileira, em Markdown, para consulta local por advogados e por IA jurídica depois do download, sem depender de servidor. Esta publicação é um pré-lançamento parcial da Fase 1: contém 105 normas e 14.368 artigos, com texto literal, hashes, fonte oficial e licença por ficha.

## Estado atual

`manifesto.json` é a fonte dos números. O pacote de conteúdo passou as checagens de duplicata e comparação textual (`105/105`, `DIFERENCAS=0`). Onze fichas têm `situacao: desconhecida` porque a fonte não entregou uma versão `Current` verificável; uma ficha foi marcada `revogada` por declaração explícita do Senado. Isso não é uma garantia de vigência para as desconhecidas.

## Como consultar

Abra os arquivos de `acervo/` e procure por `Art.`. O frontmatter contém a URN, o número, a data, a licença, o hash, o link oficial e a situação. O SQLite e o MCP local serão entregues na Fase 2; este pacote ainda oferece somente consulta textual compatível com o app atual.

## Fontes e limites

Os textos desta fase vieram de `normas.leg.br` pela rota pública de conteúdo. Veja [`docs/FONTES.md`](docs/FONTES.md), [`NOTICE.md`](NOTICE.md) e [`manifesto.json`](manifesto.json). O acervo não substitui o Diário Oficial nem o advogado, e não promete cobertura integral do Brasil.

## Projeto relacionado

DZ23 Jurídico.IA: https://github.com/dz23juridico/app
