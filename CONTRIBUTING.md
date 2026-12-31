# Contribuindo

Toda alteração jurídica deve preservar a fonte, a URL, o hash, a licença e a data de coleta. Não edite texto normativo manualmente para corrigir divergências: registre a fonte e a diferença.

Antes de abrir uma alteração, execute:

```powershell
python -m compileall -q scripts
python scripts/verificar_essenciais.py
python scripts/conferir_fontes.py
python scripts/conferir_textos.py
python scripts/verificar_duplicatas.py
python scripts/aceite_fase1.py
```

Mudanças em `acervo/` precisam de evidência oficial atualizada. Não inclua segredos, dumps, cache ou os arquivos brutos ignorados.
