from __future__ import annotations

import csv
from pathlib import Path


def main() -> int:
    rows = list(csv.DictReader(Path("dados/essenciais.csv").open(encoding="utf-8", newline="")))
    urns = [row["urn"] for row in rows]
    errors = []
    if len(urns) != len(set(urns)):
        errors.append("URN_DUPLICADA")
    if len({row["numero"] + "/" + row["ano"] for row in rows}) != len(rows):
        errors.append("IDENTIDADE_NUMERO_ANO_DUPLICADA")
    print(f"NORMAS={len(rows)}")
    print(f"URN_DUPLICADA={sum(x == 'URN_DUPLICADA' for x in errors)}")
    print(f"FALHAS={len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
