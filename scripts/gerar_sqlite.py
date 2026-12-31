#!/usr/bin/env python3
"""Gera o SQLite parcial da Fase 2 a partir de ``acervo/`` e ``manifesto.json``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from dz23_acervo import build_database  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=ROOT)
    parser.add_argument("--saida", type=Path, default=None)
    parser.add_argument("--manifesto", type=Path, default=None)
    args = parser.parse_args()
    root = args.raiz.resolve()
    output = (args.saida or root / "leis-essencial-PARCIAL.sqlite").resolve()
    manifest = args.manifesto.resolve() if args.manifesto else root / "manifesto.json"
    result = build_database(root, output, manifest)
    print(f"SQLITE={result.output}")
    print(f"NORMAS={result.normas}")
    print(f"DISPOSITIVOS={result.dispositivos}")
    print(f"VERSOES={result.versoes}")
    print(f"EVIDENCIAS={result.evidencias}")
    print(f"SHA256={result.database_sha256}")
    print(f"MANIFESTO_SHA256={result.manifest_sha256}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
