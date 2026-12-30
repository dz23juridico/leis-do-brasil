# Estado do acervo — GOAL V4

## Checkpoint — início da Fase 1

PROGRESSO DO PROJETO: 6%  (antes: 5%)
Fase atual: 1, Pacote Essencial: 27.5% (coleta e documentação passaram; qualidade/aceite ainda abertos)
Já dá para usar: ainda não há pacote publicado neste clone.
Feito agora: inventário fechado com 105 normas, textos oficiais baixados para 105/105, hashes e licenças presentes; comparação textual 105/105 sem diferenças; documentação e manifesto conferidos.
Falta nesta fase: o portão de qualidade ainda tem 6 vigências desconhecidas; construir o pacote com limites, executar aceite, publicar pré-lançamento e receber auditoria externa.
Previsão desta fase: ainda sem base para prever (apenas uma etapa da Fase 1 concluída).
Previsão do projeto: ainda sem base para prever (menos de três etapas concluídas).
Confiança: média; o clone e o disco foram verificados, mas as fontes oficiais ainda não foram coletadas.
Bloqueios e quem resolve: nenhum bloqueio técnico confirmado.
Preciso de você: nada nesta etapa.

## Evidências reais

- `git ls-remote https://github.com/dz23juridico/leis-do-brasil.git`: `exit 0`, HEAD `3d3b51d7f45f8b6f8e0b4891da1c811fead495a5`.
- `git clone --depth 1 ...`: `exit 0`; o clone inicial continha apenas `LICENSE`.
- `git switch -c acervo/v4`: `exit 0`; branch atual confirmada.
- `git branch --show-current; ...`: `exit 0`; saída completa em `registros/prova-fase0.txt`, SHA-256 `70F84195A0F3231B7CCA5A3700DD7F75E81CD1A8E9EA76856C5E0D3C5B02BD69`.
- `python scripts/verificar_essenciais.py`: `exit 0`; `TOTAL=105`, `URN_DUPLICADA=0`, campos obrigatórios preenchidos; saída em `registros/prova-fase1-inventario.txt`, SHA-256 `D2749E1872094C6772EA72BF3C946368CA94F09F7DC895C398CCD7002381B8E3`.
- `python scripts/conferir_fontes.py`: `exit 0`; `NORMAS_CATALOGADAS=105`, `TEXTOS_OFICIAIS=105`, `LICENCAS_COM_HASH=105`, `FALHAS=0`; saída em `registros/prova-fase1-fontes.txt`, SHA-256 `F72BEE1D1980CA9A68A4C4D019419089F56D4683931314DB3313E6473BF9BFFC`.
- `python scripts/conferir_textos.py`: `exit 0`; `NORMAS_COMPARADAS=105`, `DIFERENCAS=0`.
- `python scripts/verificar_duplicatas.py`: `exit 0`; `NORMAS=105`, `URN_DUPLICADA=0`, `FALHAS=0`.
- `python scripts/portao_qualidade.py`: `exit 1` de forma esperada; `FALHAS_PORTAO=0`, mas `VIGENCIA_PENDENTE=6`.
- `python scripts/verificar_documentacao.py`: `exit 0`; `ARQUIVOS_OBRIGATORIOS=7`, `MANIFESTO_NORMAS=105`, `FALHAS=0`; saída em `registros/prova-fase1-documentacao.txt`, SHA-256 `A704896F16837B06A80013F4DD10E994D62557243A7381C406F8BD1838CC4966`.
- Senado: `102` consultas numeradas resolvidas, `2` não encontradas após duas tentativas (`LEI 8.935/1995` e `LEI 11.079/2005`). A fonte oficial `normas.leg.br` identificou correções de ano/data como `8.935/1994` e `11.079/2004`; o catálogo foi corrigido e a discrepância fica registrada em `registros/falhas-senado.jsonl`.
- Medição do volume C: `735529107456` bytes livres (`685,01 GiB`); limite operacional desta execução: metade do livre, sem ultrapassar 60 GB para novas coletas.
- Fontes locais reaproveitáveis identificadas fora deste clone: árvores extraídas de `lexifina/brazil-law`, `danalec/legalize-br` e `ctresb/leis`; o staging do build anterior permanece fora deste repositório e não é tratado como pacote publicado.

## Regra de publicação

O pacote essencial só será marcado como pronto após os comandos de aceite, conferência oficial, verificação de limites, download de volta do GitHub e auditoria externa exigidos pelo GOAL V4. Sem isso, o status permanece `PARTIAL` ou `NOT_TESTED`.
