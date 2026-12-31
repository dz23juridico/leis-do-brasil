from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path


EXPECTED = {"Constituição": 1, "decreto-lei": 6, "lei-complementar": 8, "lei": 87, "decreto": 3}
REQUIRED = {"urn", "tipo", "numero", "ano", "data", "url_oficial"}


def main() -> int:
    path = Path("dados/essenciais.csv")
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    errors = []
    if len(rows) != 105:
        errors.append(f"total={len(rows)} esperado=105")
    counts = Counter(row["tipo"] for row in rows)
    if dict(counts) != EXPECTED:
        errors.append(f"tipos={dict(counts)} esperado={EXPECTED}")
    for field in REQUIRED:
        missing = [row["numero"] for row in rows if not row.get(field)]
        if missing:
            errors.append(f"campo={field} ausente={missing}")
    urns = [row["urn"] for row in rows]
    if len(urns) != len(set(urns)):
        errors.append("URN_DUPLICADA")
    if errors:
        for error in errors:
            print(f"FAIL={error}")
        return 1
    print("TOTAL=105")
    print("TIPOS=Constituição:1,decreto-lei:6,lei-complementar:8,lei:87,decreto:3")
    print("URN_DUPLICADA=0")
    print("CAMPOS_OBRIGATORIOS=preenchidos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
