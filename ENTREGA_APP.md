# Entrega para o DZ23 Jurídico.IA

Status: pré-release público parcial; não é aprovação final da Fase 1.

- Branch: `acervo/v4`.
- Release Markdown: [`v0.1.0-rc.2`](https://github.com/dz23juridico/leis-do-brasil/releases/tag/v0.1.0-rc.2), prerelease.
- Release SQLite/MCP: [`v0.2.0-rc.1`](https://github.com/dz23juridico/leis-do-brasil/releases/tag/v0.2.0-rc.1), prerelease, com o asset `leis-essencial-PARCIAL.sqlite`.
- PR: [#1](https://github.com/dz23juridico/leis-do-brasil/pull/1).
- Pacote pesquisável: `acervo/`, um Markdown por norma.
- Manifesto: `manifesto.json`.
- Contagem atual: executar `python scripts/gerar_pacote_essencial.py` e conferir o manifesto.
- Licença do código: `LICENSE` MIT; licença dos textos: por ficha, no frontmatter e no manifesto.
- O pacote SQLite contém 105 normas, 14.368 dispositivos, FTS5 e as quatro funções locais; o MCP usa `stdio` e não abre porta de rede.
- O pacote permanece `PARCIAL`: 11 normas ainda têm vigência desconhecida na Fase 1.

Antes de instalar, conferir o commit e o SHA-256 do arquivo baixado do GitHub. SHA-256 do SQLite da `v0.2.0-rc.1`: `571b6f0b51dc358a3d38123cb9bf67fca9e56e3a9b4b89d3f00643545d7c58f8`; tamanho: `64.065.536` bytes.

Evidência do download da release atual: `registros/prova-fase1-release-rc2.txt`.
Evidência do banco e do aceite local: `registros/prova-fase2-pacote.txt`, `registros/prova-fase2-node-mcp.txt` e auditoria em `auditorias/fase-2.json`.
