#!/usr/bin/env python3
"""Valida a presença e o escopo de um relatório externo da Fase 1.

O relatório deve ser produzido por um revisor independente e colocado em
auditorias/fase-1.json. Este script não produz nem aprova o relatório.
"""

from __future__ import annotations

import json
import sys
import argparse
from pathlib import Path


REQUIRED = {"commit", "auditor", "resultado", "achados"}
BLOCKING = {"alta", "crítica", "critica", "critical", "high"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fase", nargs="?", type=int, default=1)
    args = parser.parse_args()
    path = Path("auditorias") / f"fase-{args.fase}.json"
    if not path.exists():
        print(f"AUDITORIA=NOT_RUN arquivo ausente: {path}")
        return 1
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"AUDITORIA=FAIL relatório inválido: {exc}")
        return 1
    missing = sorted(REQUIRED - set(report))
    if missing:
        print(f"AUDITORIA=FAIL campos ausentes: {','.join(missing)}")
        return 1
    if not isinstance(report["achados"], list):
        print("AUDITORIA=FAIL achados deve ser uma lista")
        return 1
    open_blockers = [
        finding for finding in report["achados"]
        if isinstance(finding, dict)
        and str(finding.get("severidade", "")).casefold() in BLOCKING
        and str(finding.get("status", "aberto")).casefold() not in {"corrigido", "fechado", "resolvido"}
    ]
    result = str(report["resultado"]).casefold()
    if open_blockers or result not in {"pass", "aprovada", "aprovado", "passou", "aprovado_com_ressalvas", "aprovada_com_ressalvas"}:
        print(f"AUDITORIA=FAIL commit={report['commit']} achados_bloqueadores={len(open_blockers)} resultado={report['resultado']}")
        return 1
    print(f"AUDITORIA=PASS commit={report['commit']} auditor={report['auditor']} achados={len(report['achados'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
