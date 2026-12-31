# Fontes verificadas

## Fase 1

| Fonte | Endereço testado | Resultado | Uso |
|---|---|---|---|
| normas.leg.br — metadados | `https://normas.leg.br/api/public/normas?urn=<URN>&tipo_documento=maior-detalhe` | 105/105 respostas utilizáveis | identificação, licença, relações e versão |
| normas.leg.br — conteúdo | `https://normas.leg.br/api/public/binario/<id>/texto` | 105/105 textos baixados | texto publicado e hash |
| Senado — detalhes | `https://legis.senado.leg.br/dadosabertos/legislacao/<tipo>/<numero>/<ano>` | 105/105 consultados | data, relações e atualização |
| Planalto | `https://www.planalto.gov.br/ccivil_03/` | acesso intermitente; usado como conferência auxiliar | não substitui a fonte licenciada do pacote |

O `contentUrl` retornado pelo metadata usava `/api/binario/`, que respondeu 404 neste ambiente. A rota pública equivalente `/api/public/binario/` respondeu 200; a troca está registrada no coletor e não altera o texto.

## Licença e atribuição

Os 105 metadados retornaram `https://creativecommons.org/licenses/by/4.0/`. Cada ficha conserva a licença, a fonte, o endereço oficial, o hash bruto e o hash do texto. A atribuição exigida está em `NOTICE.md` e no `manifesto.json`.

## Pendências verificáveis

As 11 URNs abaixo têm texto oficial baixado, mas não foram marcadas automaticamente como vigentes porque o metadata não apresentou uma codificação `Current`: `urn:lex:br:federal:lei.complementar:2025-01-16;214`, `urn:lex:br:federal:lei:1985-09-02;7357`, `urn:lex:br:federal:lei:1996-05-10;9278`, `urn:lex:br:federal:lei:1998-02-19;9609`, `urn:lex:br:federal:lei:1999-12-03;9882`, `urn:lex:br:federal:lei:2006-12-19;11417`, `urn:lex:br:federal:lei:2008-11-05;11804`, `urn:lex:br:federal:lei:2009-12-22;12153`, `urn:lex:br:federal:lei:2021-04-01;14133`, `urn:lex:br:federal:decreto:1999-05-06;3048` e `urn:lex:br:federal:decreto:2013-03-15;7962`.

O Decreto 11.034/2022 foi separado dessa pendência e marcado `revogada`: o Senado registra `situacao=R`, declaração de revogação total pelo Decreto 13.135/2026 e eficácia em 02/11/2026. Evidência: `registros/prova-fase1-revogacao.txt`.
