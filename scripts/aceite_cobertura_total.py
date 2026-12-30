#!/usr/bin/env python3
"""Verifica a cobertura individual de todas as 105 normas do Essential."""

from __future__ import annotations

import csv
import random
import sys
from pathlib import Path

from aceite_fase1 import ORDERINGS, search, load_documents


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    rows = list(csv.DictReader((root / "dados/essenciais.csv").open(encoding="utf-8", newline="")))
    documents = load_documents(root)
    by_file = {str(item["file"]): item for item in documents}
    ordered = [documents[:], list(reversed(documents)), documents[:]]
    random.Random(20261230).shuffle(ordered[2])
    failures: list[str] = []
    checks = 0
    for row in rows:
        expected = f"{row['slug']}.md"
        query = row["urn"]
        if expected not in by_file:
            failures.append(f"arquivo ausente: {expected}")
            continue
        for name, docs in zip(ORDERINGS, ordered):
            checks += 1
            results = search(docs, query)
            if expected not in results:
                failures.append(f"{row['urn']} ausente em {name}")
    print(f"CASOS={len(rows)}")
    print(f"NORMAS={len(documents)}")
    print(f"COBERTURA_NORMAS={len(rows)}/{len(documents)}")
    print(f"CHECKS={checks}")
    print(f"FALHAS={len(failures)}")
    if failures:
        for failure in failures[:20]:
            print(f"FAIL={failure}")
        return 1
    print("COBERTURA_TOTAL=PASS")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
