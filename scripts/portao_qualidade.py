from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path


BAD = re.compile(r"(?i)(captcha|page not found|404 not found|access denied|error 5\d\d|<html|\ufffd)")


def frontmatter(raw: str) -> tuple[dict[str, str], str]:
    if not raw.startswith("---\n"):
        raise ValueError("frontmatter ausente")
    end = raw.find("\n---\n", 4)
    if end < 0:
        raise ValueError("frontmatter sem fechamento")
    data = {}
    for line in raw[4:end].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip().strip('"')
    return data, raw[end + 6:]


def main() -> int:
    manifest = json.loads(Path("manifesto.json").read_text(encoding="utf-8"))
    rows = list(csv.DictReader(Path("dados/essenciais.csv").open(encoding="utf-8", newline="")))
    errors = []
    pending = []
    if manifest.get("normas") != 105 or len(rows) != 105:
        errors.append("total_diferente_de_105")
    urns = []
    for item in manifest["registros"]:
        path = Path(item["arquivo"])
        try:
            raw = path.read_text(encoding="utf-8")
            meta, body = frontmatter(raw)
            urns.append(meta.get("urn"))
            if meta.get("selo") != "conferida" or not meta.get("licenca") or not meta.get("url_oficial"):
                errors.append(f"metadados:{path}")
            if not meta.get("vigencia_verificada_em") or meta.get("status") == "desconhecida":
                pending.append(str(path))
            if BAD.search(body):
                errors.append(f"ruido:{path}")
            if len(body.encode()) > 50 * 1024 * 1024:
                errors.append(f"arquivo_maior_50MB:{path}")
            digest = hashlib.sha256(body.rstrip("\n").encode()).hexdigest()
            if digest != item["sha256"]:
                errors.append(f"hash:{path}")
            article_count = len(re.findall(r"(?m)^Art\.\s*\d+", body))
            if article_count != int(item["artigos"]):
                errors.append(f"artigos:{path}:{article_count}!={item['artigos']}")
        except Exception as exc:
            errors.append(f"arquivo:{path}:{exc}")
    if len(urns) != len(set(urns)):
        errors.append("URN_DUPLICADA")
    print(f"NORMAS={len(urns)}")
    print(f"FALHAS_PORTAO={len(errors)}")
    print(f"VIGENCIA_PENDENTE={len(pending)}")
    if errors:
        for error in errors[:20]:
            print(f"FAIL={error}")
        return 1
    if pending:
        print("FAIL=vigencia não verificada para todas as normas")
        return 1
    print("PORTAO=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
