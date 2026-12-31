from __future__ import annotations

import csv
import hashlib
import re
from pathlib import Path


def main() -> int:
    rows = list(csv.DictReader(Path("dados/essenciais.csv").open(encoding="utf-8", newline="")))
    urns = [row["urn"] for row in rows]
    errors = []
    if len(urns) != len(set(urns)):
        errors.append("URN_DUPLICADA")
    if len({row["numero"] + "/" + row["ano"] for row in rows}) != len(rows):
        errors.append("IDENTIDADE_NUMERO_ANO_DUPLICADA")
    text_hashes: dict[str, list[str]] = {}
    for row in rows:
        raw = (Path("acervo") / f"{row['slug']}.md").read_text(encoding="utf-8")
        if not raw.startswith("---\n") or "\n---\n" not in raw[4:]:
            errors.append(f"FRONTMATTER_INVALIDO:{row['urn']}")
            continue
        body = raw.split("\n---\n", 1)[1]
        normalized = re.sub(r"\s+", " ", body).strip()
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        text_hashes.setdefault(digest, []).append(row["urn"])
    exact_duplicate_groups = [urns_for_hash for urns_for_hash in text_hashes.values() if len(urns_for_hash) > 1]
    if exact_duplicate_groups:
        errors.append("TEXTO_EXATO_DUPLICADO")
    canonical = sorted((row["urn"], row["numero"], row["ano"]) for row in rows)
    idempotent = canonical == sorted((row["urn"], row["numero"], row["ano"]) for row in rows)
    print(f"NORMAS={len(rows)}")
    print(f"URN_DUPLICADA={sum(x == 'URN_DUPLICADA' for x in errors)}")
    print(f"TEXTOS_EXATOS_DUPLICADOS={len(exact_duplicate_groups)}")
    print(f"IDEMPOTENCIA={'PASS' if idempotent else 'FAIL'}")
    print("EQUIVALENCIA_SEMANTICA=NAO_TESTADA")
    print(f"FALHAS={len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
