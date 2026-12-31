from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


def frontmatter(raw: str) -> tuple[dict[str, str], str]:
    end = raw.find("\n---\n", 4)
    if not raw.startswith("---\n") or end < 0:
        raise ValueError("frontmatter inválido")
    data = {}
    for line in raw[4:end].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip().strip('"')
    return data, raw[end + 6:]


def main() -> int:
    rows = list(csv.DictReader(Path("dados/essenciais.csv").open(encoding="utf-8", newline="")))
    logs = {}
    for line in Path("registros/coleta-oficial-normas.jsonl").read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        if item.get("status") == "ok":
            logs[item["urn"]] = item
    differences = []
    records = []
    for row in rows:
        acervo = Path("acervo") / f"{row['slug']}.md"
        _, body = frontmatter(acervo.read_text(encoding="utf-8"))
        actual = hashlib.sha256(body.rstrip("\n").encode()).hexdigest()
        source = logs.get(row["urn"])
        if source is None:
            differences.append({"urn": row["urn"], "expected": "missing", "actual": actual})
            continue
        expected = source["text_sha256"]
        records.append({
            "urn": row["urn"],
            "fonte_oficial": "normas.leg.br",
            "metadata_url": source.get("metadata_url", ""),
            "content_url": source.get("content_url", ""),
            "coletado_em": source.get("coletado_em", ""),
            "arquivo": f"acervo/{row['slug']}.md",
            "hash_fonte_texto": expected,
            "hash_acervo_texto": actual,
            "diferencas": 0 if actual == expected else 1,
        })
        if actual != expected:
            differences.append({"urn": row["urn"], "expected": expected, "actual": actual})
    Path("registros").mkdir(exist_ok=True)
    with Path("registros/conferencia.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]) if records else ["urn"])
        writer.writeheader()
        writer.writerows(records)
    print(f"NORMAS_COMPARADAS={len(rows)}")
    print(f"DIFERENCAS={len(differences)}")
    return 1 if differences else 0


if __name__ == "__main__":
    raise SystemExit(main())
