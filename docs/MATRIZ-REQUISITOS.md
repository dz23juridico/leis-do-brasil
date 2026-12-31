# Matriz de requisitos — Fase 1

| REQ-ID | Critério | Evidência | Status |
|---|---|---|---|
| F1-INV | 105 normas no catálogo | `python scripts/verificar_essenciais.py` | PASS executado |
| F1-SRC | 105 textos oficiais com hash/licença | `python scripts/conferir_fontes.py` | PASS executado |
| F1-TXT | comparação textual sem diferenças | `python scripts/conferir_textos.py` | PASS executado |
| F1-DUP | chaves e textos exatos sem duplicatas | `python scripts/verificar_duplicatas.py` | PASS executado |
| F1-EQUIV | triagem de equivalência lexical em todos os pares | `python scripts/verificar_equivalencia.py` | PASS: 5.460 pares, 0 candidatos; semântica humana NOT_TESTED |
| F1-PKG | limites do arquivo e ausência de links/PAX | `python scripts/empacotar.py` | PASS executado |
| F1-SEARCH | 40 casos, 3 ordens, 120 checks | `python scripts/aceite_fase1.py` | PASS executado |
| F1-COVERAGE | cada uma das 105 normas encontrada nas três ordens | `python scripts/aceite_cobertura_total.py` | PASS: 315 checks |
| F1-VIG | toda norma com vigência explicitamente confirmada | `python scripts/portao_qualidade.py` | FAIL: 11 desconhecidas; 1 revogada confirmada |
| F1-AUDIT | auditoria externa do commit publicado | `python scripts/conferir_auditoria.py` + `auditorias/fase-1.json` | FAIL: relatório parcial, achado alto aberto |
| F1-PUB | pré-release e download de volta | `registros/prova-fase1-release-rc2.txt` | PASS: release e clone verificados |

O conjunto não é uma declaração de conclusão: os itens FAIL/NOT_RUN permanecem bloqueadores da Fase 1.
