from __future__ import annotations

import csv
import hashlib
import json
import re
import time
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


class TextoHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.ignore = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript"}:
            self.ignore += 1
        if tag in {"p", "div", "br", "h1", "h2", "h3", "h4", "li", "tr"} and self.ignore == 0:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"} and self.ignore:
            self.ignore -= 1
        if tag in {"p", "div", "br", "h1", "h2", "h3", "h4", "li", "tr"} and self.ignore == 0:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.ignore == 0:
            self.parts.append(data)

    def text(self) -> str:
        lines = [re.sub(r"[ \t]+", " ", x).strip() for x in "".join(self.parts).replace("\xa0", " ").splitlines()]
        return "\n".join(x for x in lines if x)


def get_json(url: str) -> dict:
    req = Request(url, headers={"Accept": "application/json", "User-Agent": "leis-do-brasil/1.0"})
    with urlopen(req, timeout=45) as response:
        return json.load(response)


def get_bytes(url: str) -> bytes:
    req = Request(url, headers={"Accept": "text/html", "User-Agent": "leis-do-brasil/1.0"})
    with urlopen(req, timeout=60) as response:
        return response.read()


def current_encoding(metadata: dict) -> dict:
    encodings = metadata.get("encoding", [])
    if isinstance(encodings, dict):
        encodings = [encodings]
    candidates = [x for x in encodings if x.get("version") == "Current" or x.get("additionalType") == "CompilacaoMonoVigenteNaCD"]
    if not candidates:
        candidates = [x for x in encodings if x.get("contentUrl")]
    if not candidates:
        raise RuntimeError("metadata sem contentUrl")
    return candidates[0]


def main() -> None:
    rows = list(csv.DictReader(Path("dados/essenciais.csv").open(encoding="utf-8", newline="")))
    raw_dir = Path("registros/oficial-normas")
    raw_dir.mkdir(parents=True, exist_ok=True)
    log_path = Path("registros/coleta-oficial-normas.jsonl")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            if item.get("status") == "ok":
                done[item["urn"]] = item
    ok = 0
    fail = 0
    for row in rows:
        if row["urn"] in done:
            ok += 1
            continue
        metadata_url = f"https://normas.leg.br/api/public/normas?urn={row['urn']}&tipo_documento=maior-detalhe"
        errors = []
        found = None
        for attempt in range(1, 3):
            try:
                metadata = get_json(metadata_url)
                encoding = current_encoding(metadata)
                content_url = encoding["contentUrl"].replace("https://normas.leg.br/api/binario/", "https://normas.leg.br/api/public/binario/")
                raw = get_bytes(content_url)
                parser = TextoHTML()
                parser.feed(raw.decode("utf-8", errors="replace"))
                text = parser.text()
                if "Art." not in text or len(text) < 300:
                    raise RuntimeError("texto oficial sem artigos ou curto")
                stem = row["slug"]
                html_path = raw_dir / f"{stem}.html"
                text_path = raw_dir / f"{stem}.txt"
                html_path.write_bytes(raw)
                text_path.write_text(text, encoding="utf-8")
                license_url = metadata.get("license") or metadata.get("sdLicense") or encoding.get("license")
                found = {
                    "urn": row["urn"], "status": "ok", "metadata_url": metadata_url, "content_url": content_url,
                    "official_id": metadata.get("legislationIdentifier"), "date": metadata.get("legislationDate"),
                    "license": license_url, "headline": metadata.get("headline"), "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(), "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                    "artigos": len(re.findall(r"(?m)^Art\.\s*\d+", text)), "coletado_em": datetime.now().isoformat(timespec="seconds"),
                }
                break
            except Exception as exc:
                errors.append(f"tentativa={attempt}: {exc}")
                if attempt == 1:
                    time.sleep(30)
        if found:
            with log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(found, ensure_ascii=False) + "\n")
            ok += 1
        else:
            fail += 1
            item = {"urn": row["urn"], "status": "falha", "metadata_url": metadata_url, "erros": errors, "coletado_em": datetime.now().isoformat(timespec="seconds")}
            with log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
            print(f"FALHA={row['numero']}/{row['ano']}")
        time.sleep(1.05)
    print(f"OK={ok}")
    print(f"FALHAS={fail}")
    print(f"TOTAL={len(rows)}")


if __name__ == "__main__":
    main()
