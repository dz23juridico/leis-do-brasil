# Estado do acervo — GOAL V4

## Checkpoint — início da Fase 1

PROGRESSO DO PROJETO: 15% (progresso.py é a fonte autoritativa)
Fase atual: 1, Pacote Essencial: 77.5% (provas locais passaram; portão de vigência e auditoria ainda abertos)
Já dá para usar: pacote local commitado, empacotado e publicado no pré-release `v0.1.0-rc.2`; a aprovação da auditoria ainda está pendente.
Feito agora: inventário fechado com 105 normas, textos oficiais baixados para 105/105, hashes e licenças presentes; comparação textual 105/105 sem diferenças; documentação e manifesto conferidos; duplicatas exatas zeradas; triagem lexical de 5.460 pares sem candidatos; pacote dentro dos limites; 40 buscas aceitas nas três ordens e cobertura individual 105/105 nas três ordens; ADR, threat model, rollback, matriz e documentação operacional adicionados.
Falta nesta fase: o portão de qualidade tem 11 vigências desconhecidas; 1 revogação foi confirmada oficialmente; a auditoria independente foi recebida como PARTIAL com um achado alto aberto; equivalência semântica humana ainda não foi concluída. O pré-release foi publicado e baixado de volta com 105 normas.
Previsão desta fase: ainda sem base para prever (apenas uma etapa da Fase 1 concluída).
Previsão do projeto: ainda sem base para prever (menos de três etapas concluídas).
Confiança: média; a coleta e os testes locais foram executados, mas o portão de vigência, publicação e auditoria ainda não foram concluídos.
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
- `python scripts/portao_qualidade.py`: `exit 1` de forma esperada; `FALHAS_PORTAO=0`, mas `VIGENCIA_PENDENTE=12`.
- `python scripts/verificar_documentacao.py`: `exit 0`; `ARQUIVOS_OBRIGATORIOS=7`, `MANIFESTO_NORMAS=105`, `FALHAS=0`; saída em `registros/prova-fase1-documentacao.txt`, SHA-256 `A704896F16837B06A80013F4DD10E994D62557243A7381C406F8BD1838CC4966`.
- `python scripts/verificar_duplicatas.py`: `exit 0`; `NORMAS=105`, `URN_DUPLICADA=0`, `FALHAS=0`; saída em `registros/prova-fase1-duplicatas.txt`, SHA-256 `5ED695D66BDB594451C5E669402893BBD8932E3EEC088B1F482EE6A71973D455`.
- `python scripts/empacotar.py 25406a993ff222dd2316cbd98e7083bb7b5c3c09 <arquivo.tar.gz>`: `exit 0`; `ENTRIES=115`, `COMPRESSED=2.73 MiB`, `UNCOMPRESSED=10.73 MiB`, `SEARCHABLE_FILES=105`, `SEARCHABLE_BYTES=10.63 MiB`, sem symlinks/PAX; saída em `registros/prova-fase1-pacote.txt`, SHA-256 `FE3C4816C3CA07AFB4124756832B2312FBBDC2E6FCD645CB8F5923CD1A95B300`.
- `python scripts/aceite_fase1.py`: `exit 0`; `CASOS=40`, `COBERTURA_NORMAS=40/105`, `CHECKS=120`, `CASOS_PASSARAM=40`, `FALHAS=0`; saída em `registros/prova-fase1-aceite.txt`, SHA-256 `71EE5737A47A92B8A08DEC5D9635F6437C99B484048F9C3FA87C6BF606FFAF9F`.
- `python scripts/aceite_cobertura_total.py`: `exit 0`; `CASOS=105`, `COBERTURA_NORMAS=105/105`, `CHECKS=315`, `FALHAS=0`; saída em `registros/prova-fase1-cobertura-total.txt`, SHA-256 `9E2D6A9F1A25172226C5AA0D808433E8200767E8512A8BB8C7042A033E57982B`.
- `python scripts/verificar_equivalencia.py`: `exit 0`; `PARES_AVALIADOS=5460`, `CANDIDATOS_EQUIVALENCIA_LEXICAL=0`; saída em `registros/prova-fase1-equivalencia.txt`, SHA-256 `651D6F2EF1A02A73EAC4CAF9ED2B828D962FB8C67E7CFD2D241CB6ED3630E2FD`.
- `gh release view v0.1.0-rc.2` + clone da tag: `exit 0`; SHA `960fb3e`, `ACERVO_COUNT=105`, Decreto 11.034 `revogada`, cobertura `105/105`, `315` checks, `FALHAS=0`; saída em `registros/prova-fase1-release-rc2.txt`, SHA-256 `1E203BB391D0A46576767918D184DDF8737D9E02EDA8A496F8B76CA229D83A0D`.
- `python scripts/conferir_textos.py`: `exit 0`; `NORMAS_COMPARADAS=105`, `DIFERENCAS=0`; saída em `registros/prova-fase1-conferencia.txt`, SHA-256 `2E21E5D7F37468E14B03F813264DD85788A21AC4000AD58EF205118C38B9FAF7`.
- `python scripts/conferir_auditoria.py`: `exit 1`; relatório `auditorias/fase-1.json` vinculado ao SHA `1b6637c`; resultado `partial`, 1 achado alto aberto (11 vigências desconhecidas); saída em `registros/prova-fase1-auditoria.txt`, SHA-256 `E9413423388577A7AA1C172589A83204CED9C78E55A23594A96E19652263040A`.
- `python scripts/verificar_vigencia.py` + `python scripts/aplicar_vigencia.py`: `105` verificadas, `27` vigentes, `66` parciais, `1` revogada, `11` desconhecidas; saída em `registros/prova-fase1-revogacao.txt`, SHA-256 `4EA4522B762616C25B1E5EAFC9B6A6BAECF14EF4D2B32BB8CFC435A8C1966293`.
- Senado: `102` consultas numeradas resolvidas, `2` não encontradas após duas tentativas (`LEI 8.935/1995` e `LEI 11.079/2005`). A fonte oficial `normas.leg.br` identificou correções de ano/data como `8.935/1994` e `11.079/2004`; o catálogo foi corrigido e a discrepância fica registrada em `registros/falhas-senado.jsonl`.
- Medição do volume C: `735529107456` bytes livres (`685,01 GiB`); limite operacional desta execução: metade do livre, sem ultrapassar 60 GB para novas coletas.
- Fontes locais reaproveitáveis identificadas fora deste clone: árvores extraídas de `lexifina/brazil-law`, `danalec/legalize-br` e `ctresb/leis`; o staging do build anterior permanece fora deste repositório e não é tratado como pacote publicado.

## Regra de publicação

O pacote essencial só será marcado como pronto após os comandos de aceite, conferência oficial, verificação de limites, download de volta do GitHub e auditoria externa exigidos pelo GOAL V4. Sem isso, o status permanece `PARTIAL` ou `NOT_TESTED`.
