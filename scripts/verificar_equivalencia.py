#!/usr/bin/env python3
"""Detecta candidatos a textos quase equivalentes sem remover nenhuma norma.

É uma triagem lexical determinística; candidatos exigem revisão humana e não
viram duplicata automaticamente.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path


THRESHOLD = 0.995


def normalize(value: str) -> list[str]:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", value.casefold())


def shingles(tokens: list[str], size: int = 5) -> set[tuple[str, ...]]:
    if len(tokens) < size:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[index:index + size]) for index in range(len(tokens) - size + 1)}


def body(path: Path) -> str:
    raw = path.read_text(encoding="utf-8")
    return raw.split("\n---\n", 1)[1] if "\n---\n" in raw else raw


def main() -> int:
    rows = list(csv.DictReader(Path("dados/essenciais.csv").open(encoding="utf-8", newline="")))
    texts = [(row["urn"], shingles(normalize(body(Path("acervo") / f"{row['slug']}.md")))) for row in rows]
    candidates: list[tuple[str, str, float]] = []
    comparisons = 0
    for index, (urn_a, text_a) in enumerate(texts):
        for urn_b, text_b in texts[index + 1:]:
            comparisons += 1
            if not text_a or not text_b:
                continue
            smaller, larger = sorted((len(text_a), len(text_b)))
            if smaller / larger < 0.98:
                continue
            ratio = len(text_a & text_b) / len(text_a | text_b)
            if ratio >= THRESHOLD:
                candidates.append((urn_a, urn_b, ratio))
    print(f"NORMAS={len(texts)}")
    print(f"PARES_AVALIADOS={comparisons}")
    print(f"CANDIDATOS_EQUIVALENCIA_LEXICAL={len(candidates)}")
    print(f"LIMIAR={THRESHOLD}")
    print("DECISAO_AUTOMATICA=NAO_REMOVE")
    for urn_a, urn_b, ratio in candidates[:20]:
        print(f"CANDIDATO={ratio:.6f}|{urn_a}|{urn_b}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
