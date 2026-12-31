# Threat model — corpus jurídico local

## Ativos

Texto normativo, metadados de vigência, hashes, licença, proveniência e citações produzidas pela IA.

## Ameaças e controles

| Ameaça | Impacto | Controle atual |
|---|---|---|
| Texto adulterado | resposta jurídica incorreta | hash oficial, comparação e manifesto |
| Página de erro/OCR | grounding contaminado | portão de ruído e fonte oficial |
| Vigência inferida | resposta desatualizada | `desconhecida` quando não há Current explícito |
| Prompt injection no corpus | execução ou instrução indevida | texto é dado; nunca executar instruções do documento |
| Path traversal no pacote | leitura fora do corpus | limites de caminho e rejeição de links no empacotador |
| Licença ignorada | risco de distribuição | licença e crédito no frontmatter e NOTICE |

Risco residual: as fontes e a vigência precisam ser revalidadas a cada atualização.
