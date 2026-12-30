# Plano de rollback

1. Identificar o commit ou snapshot com o manifesto inválido.
2. Interromper a instalação do pacote afetado.
3. Restaurar o último commit cujo `scripts/empacotar.py` e manifesto passaram.
4. Recriar o arquivo de pacote e validar SHA-256, contagem e testes antes de reabrir consultas.
5. Preservar o pacote defeituoso fora do caminho ativo para investigação; não sobrescrever evidências.

Rollback não transforma vigência desconhecida em vigente. Toda restauração deve registrar commit, hash, operador e data.
