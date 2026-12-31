from __future__ import annotations

import csv
import json
from pathlib import Path


def main() -> int:
    rows = list(csv.DictReader(Path("dados/essenciais.csv").open(encoding="utf-8", newline="")))
    latest = {}
    for line in Path("registros/coleta-oficial-normas.jsonl").read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        if item.get("status") == "ok":
            latest[item["urn"]] = item
    errors = []
    for row in rows:
        item = latest.get(row["urn"])
        if not item or not item.get("license") or not item.get("sha256"):
            errors.append(row["urn"])
        if not (Path("registros/oficial-normas") / f"{row['slug']}.txt").exists():
            errors.append(f"arquivo:{row['slug']}")
    print(f"NORMAS_CATALOGADAS={len(rows)}")
    print(f"TEXTOS_OFICIAIS={len(latest)}")
    print(f"LICENCAS_COM_HASH={len([x for x in latest.values() if x.get('license') and x.get('sha256')])}")
    print(f"FALHAS={len(errors)}")
    return 1 if errors or len(rows) != 105 or len(latest) != 105 else 0


if __name__ == "__main__":
    raise SystemExit(main())
