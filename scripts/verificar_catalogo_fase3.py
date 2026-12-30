#!/usr/bin/env python3
"""Verifica unicidade e campos do catálogo federal congelado."""
from __future__ import annotations

import csv
import sys
import json
from pathlib import Path


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("dados/universo-federal.csv")
    progress = Path("registros/fase3-catalogo.jsonl")
    if not path.exists():
        print(f"CATALOGO=NOT_RUN arquivo ausente: {path}"); return 1
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    required = {"norma", "tipo_senado", "numero", "ano", "url_detalhe", "url_catalogo"}
    missing = sum(1 for row in rows if not required <= set(row) or any(not row.get(key) for key in required))
    urns = [row["norma"] for row in rows]
    duplicates = len(urns) - len(set(urns))
    types = sorted({row["tipo_senado"] for row in rows})
    log_rows = []
    if progress.exists():
        for line in progress.read_text(encoding="utf-8").splitlines():
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if item.get("status") == "ok":
                log_rows.append(item)
    log_errors = sum(1 for line in progress.read_text(encoding="utf-8").splitlines() if '"status": "erro"' in line) if progress.exists() else 0
    expected = 522
    if log_rows and len(log_rows) != expected:
        print(f"CONSULTAS_OK={len(log_rows)}/{expected}")
        print("CATALOGO=FAIL consulta incompleta")
        return 1
    print(f"CATALOGO_REGISTROS={len(rows)}")
    print(f"TIPOS={','.join(types)}")
    print(f"URN_DUPLICADA={duplicates}")
    print(f"CAMPOS_AUSENTES={missing}")
    print(f"CONSULTAS_ERRO={log_errors}")
    ok = bool(rows) and not missing and not duplicates and len(log_rows) == expected and not log_errors
    print("CATALOGO=PASS" if ok else "CATALOGO=FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
