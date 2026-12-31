from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dz23_acervo import Acervo, build_database  # noqa: E402


@pytest.fixture(scope="module")
def database_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("fase2") / "leis-essencial-PARCIAL.sqlite"
    build_database(ROOT, path)
    return path


def test_schema_counts_and_fts(database_path: Path) -> None:
    with sqlite3.connect(database_path) as connection:
        names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'virtual table')"
            )
        }
        assert {"norma", "dispositivo", "versao", "evidencia", "relacao", "precedente", "meta", "dispositivo_fts"} <= names
        assert connection.execute("SELECT COUNT(*) FROM norma").fetchone()[0] == 105
        assert connection.execute("SELECT COUNT(*) FROM dispositivo").fetchone()[0] == 14368
        assert connection.execute("SELECT COUNT(*) FROM versao").fetchone()[0] == 14368
        tokenizer = connection.execute(
            "SELECT sql FROM sqlite_master WHERE name = 'dispositivo_fts'"
        ).fetchone()[0]
        assert "unicode61 remove_diacritics 2" in tokenizer


def test_functions_return_literal_content(database_path: Path) -> None:
    with Acervo.open(database_path) as database:
        found = database.buscar("codigo penal", 20)
        assert any(row["arquivo"] == "acervo/2848.md" for row in found)
        device = database.obter_dispositivo("10406.md", "Art. 1º")
        assert device is not None
        assert "Art. 1º" in device["texto"]
        assert "Toda pessoa é capaz" in device["texto"]
        version = database.redacao_em(device["urn"], "1", "2026-12-30")
        assert version is not None
        assert version["texto"] == device["texto"]


def test_article_key_does_not_collapse_54_and_54_a(database_path: Path) -> None:
    with Acervo.open(database_path) as database:
        plain = database.obter_dispositivo("8078.md", "Art. 54")
        suffixed = database.obter_dispositivo("8078.md", "Art. 54-A")
        assert plain is not None and suffixed is not None
        assert plain["id"] != suffixed["id"]
        assert database.conferir_citacao("art. 54-A do CDC", None, suffixed["texto"])["status"] == "confirmada"


@pytest.mark.parametrize(
    ("citation", "expected"),
    [
        (lambda row: {"urn": row["urn"], "dispositivo": "1", "texto": row["texto"]}, "confirmada"),
        (lambda row: {"urn": row["urn"], "dispositivo": "1", "texto": "texto alterado"}, "texto_diferente"),
        (lambda row: {"urn": row["urn"], "dispositivo": "9999", "texto": "x"}, "nao_encontrada"),
        (lambda row: {"urn": "urn:lex:br:federal:decreto:2022-04-05;11034", "dispositivo": "1", "texto": "x"}, "revogada"),
        (lambda row: {"urn": row["urn"], "dispositivo": "1"}, "sem_dado"),
    ],
)
def test_conferir_citacao(database_path: Path, citation, expected: str) -> None:
    with Acervo.open(database_path) as database:
        device = database.obter_dispositivo("10406.md", "1")
        assert device is not None
        assert database.conferir_citacao(citation(device))["status"] == expected


def test_generation_is_deterministic(database_path: Path, tmp_path: Path) -> None:
    second = tmp_path / "second.sqlite"
    build_database(ROOT, second)
    assert hashlib.sha256(database_path.read_bytes()).digest() == hashlib.sha256(second.read_bytes()).digest()

