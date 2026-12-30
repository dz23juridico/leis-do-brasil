from __future__ import annotations

import json
from pathlib import Path


def main() -> int:
    required = [
        "README.md", "NOTICE.md", "LICENSE", "docs/FONTES.md", "manifesto.json",
        "ENTREGA_APP.md", ".gitattributes", "llms.txt", "CITATION.cff",
        "CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md",
        "docs/ADR-001-pacote-essential.md", "docs/THREAT-MODEL.md",
        "docs/ROLLBACK.md", "docs/MATRIZ-REQUISITOS.md",
    ]
    missing = [x for x in required if not Path(x).exists()]
    manifest = json.loads(Path("manifesto.json").read_text(encoding="utf-8"))
    errors = list(missing)
    if manifest.get("normas") != 105 or manifest.get("arquivos") != 105:
        errors.append("manifesto_contagem")
    if "normas.leg.br" not in Path("docs/FONTES.md").read_text(encoding="utf-8"):
        errors.append("fonte_ausente")
    if "NOTICE" not in Path("README.md").read_text(encoding="utf-8"):
        errors.append("README_sem_NOTICE")
    print(f"ARQUIVOS_OBRIGATORIOS={len(required)}")
    print(f"MANIFESTO_NORMAS={manifest.get('normas')}")
    print(f"FALHAS={len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
