#!/usr/bin/env python3
"""Aceite determinístico e funcional do banco SQLite da Fase 2."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from dz23_acervo import Acervo, build_database  # noqa: E402


def _build(path: Path):
    return build_database(ROOT, path)


def _counts(path: Path) -> dict[str, int]:
    with sqlite3.connect(path) as connection:
        return {
            table: int(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
            for table in ("norma", "dispositivo", "versao", "evidencia")
        }


def check_determinism() -> tuple[bool, list[str]]:
    with tempfile.TemporaryDirectory(prefix="dz23-fase2-", ignore_cleanup_errors=True) as directory:
        first_path = Path(directory) / "first.sqlite"
        second_path = Path(directory) / "second.sqlite"
        first = _build(first_path)
        second = _build(second_path)
        same_counts = _counts(first_path) == _counts(second_path)
        same_hash = hashlib.sha256(first_path.read_bytes()).digest() == hashlib.sha256(second_path.read_bytes()).digest()
        return same_counts and same_hash, [
            f"CONTAGENS_IGUAIS={'PASS' if same_counts else 'FAIL'}",
            f"HASH_SQLITE_IGUAL={'PASS' if same_hash else 'FAIL'}",
            f"SHA256={first.database_sha256}",
            f"SHA256_REPETIDA={second.database_sha256}",
        ]


def check_functional(database_path: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []
    with Acervo.open(database_path) as database:
        results = database.buscar("codigo penal", 20)
        if not any(row["arquivo"] == "acervo/2848.md" for row in results):
            errors.append("busca não encontrou 2848.md")
        article = database.obter_dispositivo("10406.md", "Art. 1º")
        if article is None or "Toda pessoa" not in article["texto"]:
            errors.append("obter_dispositivo não retornou o texto literal do Código Civil")
        version = database.redacao_em("10406.md", "1", "2026-12-30")
        if version is None or version["texto"] != article["texto"]:
            errors.append("redacao_em não retornou a versão literal")
        confirmed = database.conferir_citacao(
            {"urn": article["urn"], "dispositivo": "1", "texto": article["texto"]}
        )
        if confirmed["status"] != "confirmada":
            errors.append(f"citação confirmada retornou {confirmed['status']}")
        different = database.conferir_citacao(
            {"urn": article["urn"], "dispositivo": "1", "texto": "texto alterado"}
        )
        if different["status"] != "texto_diferente":
            errors.append(f"citação diferente retornou {different['status']}")
        missing = database.conferir_citacao(article["urn"], "9999", "x")
        if missing["status"] != "nao_encontrada":
            errors.append(f"citação ausente retornou {missing['status']}")
        revoked = database.conferir_citacao("11034.md", "1", "x")
        if revoked["status"] != "revogada":
            errors.append(f"citação revogada retornou {revoked['status']}")
        no_data = database.conferir_citacao({"urn": article["urn"], "dispositivo": "1"})
        if no_data["status"] != "sem_dado":
            errors.append(f"citação sem texto retornou {no_data['status']}")
    return not errors, errors


def check_package(database_path: Path) -> tuple[bool, list[str]]:
    sidecar = database_path.with_suffix(database_path.suffix + ".manifest.json")
    payload = {
        "schema": "dz23.acervo.fase2.sqlite-manifest.v1",
        "arquivo": database_path.name,
        "sha256": hashlib.sha256(database_path.read_bytes()).hexdigest(),
        "contagens": _counts(database_path),
    }
    sidecar.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    loaded = json.loads(sidecar.read_text(encoding="utf-8"))
    ok = loaded == payload and loaded["sha256"] == payload["sha256"]
    return ok, [f"MANIFESTO_HASH={'PASS' if ok else 'FAIL'}", f"MANIFESTO={sidecar}"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--determinismo", action="store_true")
    parser.add_argument("--pacote", action="store_true")
    args = parser.parse_args()
    lines: list[str] = []
    passed = True

    if args.determinismo:
        ok, detail = check_determinism()
        lines.extend(detail)
        passed = passed and ok

    if args.db:
        database_path = args.db.resolve()
    elif args.pacote:
        database_path = (ROOT / "leis-essencial-PARCIAL.sqlite").resolve()
        result = _build(database_path)
        lines.append(f"SQLITE={result.output}")
    else:
        with tempfile.TemporaryDirectory(prefix="dz23-fase2-aceite-", ignore_cleanup_errors=True) as directory:
            database_path = Path(directory) / "aceite.sqlite"
            result = _build(database_path)
            ok, detail = check_functional(database_path)
            lines.extend(detail)
            lines.extend([f"NORMAS={result.normas}", f"DISPOSITIVOS={result.dispositivos}"])
            passed = passed and ok
            print("\n".join(lines))
            print(f"FALHAS={0 if passed else len(detail)}")
            print(f"ACEITE={'PASS' if passed else 'FAIL'}")
            return 0 if passed else 1

    if not database_path.exists():
        result = _build(database_path)
        lines.append(f"SQLITE={result.output}")
    if args.pacote:
        ok, detail = check_package(database_path)
        lines.extend(detail)
        passed = passed and ok
    ok, detail = check_functional(database_path)
    lines.extend(detail)
    passed = passed and ok
    print("\n".join(lines))
    print(f"FALHAS={0 if passed else len(detail)}")
    print(f"ACEITE={'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
