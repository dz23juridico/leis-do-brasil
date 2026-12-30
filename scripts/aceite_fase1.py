#!/usr/bin/env python3
"""Aceite determinístico do pacote Essential, sem dependência de serviços externos."""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import unicodedata
from pathlib import Path


MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
MAX_RESULTS = 20
ORDERINGS = ("alfabetica", "reversa", "embaralhada-semente-20261230")
TOKEN_RE = re.compile(r"[a-z0-9]+")


def normalized_tokens(value: str) -> tuple[str, ...]:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return tuple(TOKEN_RE.findall(value.casefold()))


def load_documents(root: Path) -> list[dict[str, object]]:
    files = sorted((root / "acervo").glob("*.md"), key=lambda p: p.name)
    documents = []
    for path in files:
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        documents.append(
            {
                "file": path.name,
                "size": len(raw),
                "text": text,
                "tokens": normalized_tokens(text),
            }
        )
    return documents


def search(documents: list[dict[str, object]], query: str) -> list[str]:
    query_tokens = normalized_tokens(query)
    if not query_tokens:
        return []
    scored = []
    for document in documents:
        tokens = document["tokens"]
        token_set = set(tokens)
        matched = sum(token in token_set for token in query_tokens)
        if matched == len(query_tokens):
            # O desempate por nome torna o resultado independente da ordem de entrada.
            scored.append((-matched, str(document["file"])))
    scored.sort()
    return [file_name for _, file_name in scored[:MAX_RESULTS]]


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--casos", type=Path, default=Path("avaliacao/fase1-casos.json"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    cases_path = args.casos if args.casos.is_absolute() else root / args.casos
    errors: list[str] = []

    try:
        payload = json.loads(cases_path.read_text(encoding="utf-8"))
        cases = payload["casos"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        print(f"FAIL=entrada inválida: {exc}")
        return 1

    documents = load_documents(root)
    file_names = {str(document["file"]) for document in documents}
    total_bytes = sum(int(document["size"]) for document in documents)
    if len(documents) > MAX_FILES:
        fail(errors, f"limite de arquivos excedido: {len(documents)}>{MAX_FILES}")
    if total_bytes > MAX_BYTES:
        fail(errors, f"limite de bytes excedido: {total_bytes}>{MAX_BYTES}")
    if len(cases) != 40:
        fail(errors, f"quantidade de casos inválida: {len(cases)}!=40")

    ids = [case.get("id") for case in cases]
    if len(ids) != len(set(ids)):
        fail(errors, "IDs de casos duplicados")
    expected_files = [case.get("expected_file") for case in cases]
    if any(file_name not in file_names for file_name in expected_files):
        fail(errors, "caso referencia arquivo inexistente")

    rng = random.Random(20261230)
    ordering_inputs = [documents[:], list(reversed(documents)), documents[:]]
    rng.shuffle(ordering_inputs[2])
    passed = 0
    checks = 0
    ordering_results: dict[str, list[list[str]]] = {name: [] for name in ORDERINGS}
    for case in cases:
        query = str(case.get("query", ""))
        expected = str(case.get("expected_file", ""))
        case_results = []
        for ordering_name, ordered_documents in zip(ORDERINGS, ordering_inputs):
            results = search(ordered_documents, query)
            ordering_results[ordering_name].append(results)
            case_results.append(results)
            checks += 1
            if expected not in results:
                fail(errors, f"{case.get('id')}: esperado ausente ({expected})")
            elif results.index(expected) >= MAX_RESULTS:
                fail(errors, f"{case.get('id')}: esperado fora do top {MAX_RESULTS}")
        if case_results and not (case_results[0] == case_results[1] == case_results[2]):
            fail(errors, f"{case.get('id')}: ranking varia conforme a ordem de entrada")
        if case_results and expected in case_results[0] and case_results[0].index(expected) < MAX_RESULTS:
            passed += 1

    print(f"CASOS={len(cases)}")
    print(f"NORMAS={len(documents)}")
    print(f"COBERTURA_NORMAS={len(set(expected_files))}/{len(documents)}")
    print(f"BYTES_ACERVO={total_bytes}")
    print(f"LIMITE_ARQUIVOS={MAX_FILES} LIMITE_BYTES={MAX_BYTES} TOP_K={MAX_RESULTS}")
    print(f"ORDENAMENTOS={','.join(ORDERINGS)}")
    print(f"CHECKS={checks} CASOS_PASSARAM={passed}")
    if errors:
        print(f"FALHAS={len(errors)}")
        for error in errors:
            print(f"FAIL={error}")
        return 1
    print("FALHAS=0")
    print("ACEITE=PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
