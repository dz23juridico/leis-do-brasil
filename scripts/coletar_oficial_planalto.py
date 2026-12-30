from __future__ import annotations

import csv
import hashlib
import html
import json
import re
import time
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class TextoHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.ignore = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript"}:
            self.ignore += 1
        if tag in {"p", "div", "br", "h1", "h2", "h3", "li", "tr"} and self.ignore == 0:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"} and self.ignore:
            self.ignore -= 1
        if tag in {"p", "div", "h1", "h2", "h3", "li", "tr"} and self.ignore == 0:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.ignore == 0:
            self.parts.append(data)

    def text(self) -> str:
        text = html.unescape("".join(self.parts)).replace("\xa0", " ")
        lines = [re.sub(r"[ \t]+", " ", x).strip() for x in text.splitlines()]
        return "\n".join(x for x in lines if x)


def candidates(row: dict[str, str]) -> list[str]:
    n = row["numero"].replace(".", "")
    year = int(row["ano"])
    base = "https://www.planalto.gov.br/ccivil_03"
    if row["tipo"] == "Constituição":
        return [f"{base}/constituicao/constituicao.htm"]
    if row["tipo"] == "lei":
        return [f"{base}/leis/l{n}.htm", f"{base}/leis/l{n}compilado.htm"]
    if row["tipo"] == "lei-complementar":
        return [f"{base}/leis/lcp/lcp{n}.htm", f"{base}/leis/lcp/lcp{n}compilada.htm"]
    if row["tipo"] == "decreto-lei":
        return [f"{base}/decreto-lei/del{n}compilado.htm", f"{base}/decreto-lei/del{n}.htm"]
    windows = [(1999, 2002), (2003, 2006), (2007, 2010), (2011, 2014), (2015, 2018), (2019, 2022), (2023, 2026)]
    result = [f"{base}/decreto/d{n}.htm"]
    for start, end in windows:
        if start <= year <= end:
            result.insert(0, f"{base}/_ato{start}-{end}/{year}/decreto/d{n}.htm")
    return result


def baixar(url: str) -> tuple[int, bytes, str]:
    request = Request(url, headers={"User-Agent": "leis-do-brasil/1.0", "Accept": "text/html"})
    with urlopen(request, timeout=30) as response:
        raw = response.read()
        return response.status, raw, response.headers.get_content_type()


def main() -> None:
    rows = list(csv.DictReader(Path("dados/essenciais.csv").open(encoding="utf-8", newline="")))
    raw_dir = Path("registros/oficial")
    raw_dir.mkdir(parents=True, exist_ok=True)
    log_path = Path("registros/coleta-oficial.jsonl")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            if item.get("status") == "ok":
                done[item["urn"]] = item
    ok = 0
    failed = 0
    for row in rows:
        if row["urn"] in done:
            ok += 1
            continue
        found = None
        errors = []
        for url in candidates(row):
            try:
                status, raw, content_type = baixar(url)
                parser = TextoHTML()
                parser.feed(raw.decode("utf-8", errors="replace"))
                text = parser.text()
                if status != 200 or "Art." not in text or len(text) < 300:
                    errors.append(f"{url}:status={status}:texto_inválido")
                    time.sleep(1.05)
                    continue
                digest = hashlib.sha256(raw).hexdigest()
                stem = re.sub(r"[^a-z0-9-]", "", row["slug"].lower()) or digest[:16]
                (raw_dir / f"{stem}.html").write_bytes(raw)
                (raw_dir / f"{stem}.txt").write_text(text, encoding="utf-8")
                found = {"urn": row["urn"], "url": url, "status": "ok", "content_type": content_type, "bytes": len(raw), "sha256": digest, "text_sha256": hashlib.sha256(text.encode()).hexdigest(), "coletado_em": datetime.now().isoformat(timespec="seconds"), "artigos": len(re.findall(r"(?m)^Art\.\s*\d+", text))}
                break
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                errors.append(f"{url}:{exc}")
            finally:
                time.sleep(1.05)
        if found:
            with log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(found, ensure_ascii=False) + "\n")
            ok += 1
        else:
            failed += 1
            item = {"urn": row["urn"], "status": "falha", "erros": errors, "coletado_em": datetime.now().isoformat(timespec="seconds")}
            with log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
            print(f"FALHA={row['numero']}/{row['ano']}")
    print(f"OK={ok}")
    print(f"FALHAS={failed}")
    print(f"TOTAL={len(rows)}")


if __name__ == "__main__":
    main()
