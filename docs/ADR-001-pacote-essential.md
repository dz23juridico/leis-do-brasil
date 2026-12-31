# ADR-001 — Pacote Essential local

## Decisão

Publicar no branch `acervo/v4` um pacote textual local com uma norma por Markdown, frontmatter YAML e artigos preservados. O aplicativo consumidor deve ler o pacote sem depender dos repositórios de origem durante a consulta.

## Motivos

Markdown é inspecionável, versionável e adequado ao limite inicial do aplicativo. A fonte oficial e o hash ficam junto da norma para permitir citação e atualização incremental.

## Consequências

O pacote atual é federal e parcial. Vigência não confirmada fica `desconhecida`; não há inferência silenciosa. Índices vetoriais e MCP ficam para fases posteriores.
