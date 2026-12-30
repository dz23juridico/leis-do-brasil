# Auditoria externa

Esta pasta só deve receber um relatório produzido por um auditor independente, sem participação na implementação do pacote. O arquivo esperado é `fase-1.json` com:

```json
{
  "commit": "<SHA auditado>",
  "auditor": "<identidade do auditor>",
  "resultado": "pass|partial|fail",
  "achados": [
    {"id": "A-001", "severidade": "baixa", "arquivo": "...", "reproducao": "...", "status": "fechado"}
  ]
}
```

Não crie este relatório dentro do repositório para simular aprovação. Execute `python scripts/conferir_auditoria.py` somente depois de receber o arquivo real.
