# Fase 2 — banco local de busca por dispositivo

Status: `PARTIAL`. O banco é gerado localmente a partir de `acervo/` e `manifesto.json`; não depende dos repositórios de origem durante a consulta.

## Entrega verificável

- `leis-essencial-PARCIAL.sqlite`, fora do Git comum, com 105 normas e 14.368 dispositivos.
- SQLite FTS5 com `unicode61 remove_diacritics 2`.
- Tabelas: `norma`, `dispositivo`, `versao`, `evidencia`, `relacao`, `precedente`, `meta`.
- API Python em `src/dz23_acervo/core.py`: `buscar`, `obter_dispositivo`, `redacao_em` e `conferir_citacao`.
- Leitor Node 22+ em `js/reader.mjs` e MCP somente leitura por `stdio` em `mcp/server.mjs`.

## Comandos

```powershell
python scripts/gerar_sqlite.py --raiz . --saida leis-essencial-PARCIAL.sqlite
python -m pytest -q tests/test_fase2_python.py
python scripts/aceite_fase2.py
python scripts/aceite_fase2.py --determinismo
python scripts/aceite_fase2.py --pacote
node js/test_client.mjs
```

O banco permanece `PARCIAL` porque a Fase 1 ainda tem 11 vigências desconhecidas. A busca não promove uma norma desconhecida a vigente e `conferir_citacao` pode responder `sem_dado`, `nao_encontrada`, `texto_diferente`, `revogada` ou `confirmada`.

## Limitações

`redacao_em` só possui a versão coletada da Fase 1; histórico completo entra em fase posterior. Equivalência semântica humana, métricas de latência em máquina de produção e auditoria independente da Fase 2 ainda não foram homologadas.
