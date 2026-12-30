from __future__ import annotations

import csv
import json
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen


SIGLAS = {"lei": "LEI", "lei-complementar": "LCP", "decreto-lei": "DEL", "decreto": "DEC"}
URN_TIPOS = {"lei-complementar": "lei.complementar", "decreto-lei": "decreto.lei"}


def buscar(tipo: str, numero: str, ano: str) -> dict:
    n = numero.replace(".", "")
    url = f"https://legis.senado.leg.br/dadosabertos/legislacao/{SIGLAS[tipo]}/{quote(n)}/{ano}"
    req = Request(url, headers={"Accept": "application/json", "User-Agent": "leis-do-brasil/1.0"})
    with urlopen(req, timeout=30) as response:
        payload = json.load(response)
    docs = payload.get("DetalheDocumento", {}).get("documentos", {}).get("documento", [])
    if isinstance(docs, dict):
        docs = [docs]
    if not docs:
        raise RuntimeError(f"norma não encontrada: {url}")
    ident = docs[0].get("identificacao", {})
    parts = ident["norma"].split("-")
    urn = f"urn:lex:br:federal:{URN_TIPOS.get(tipo, tipo)}:{parts[2]}-{parts[3]}-{parts[4]};{parts[1]}"
    return {"url": url, "urn": urn, "norma": ident.get("norma"), "data": datetime.strptime(ident["dataassinatura"], "%d/%m/%Y").date().isoformat(), "titulo": ident.get("normaNome", "")}


def main() -> None:
    path = Path("dados/essenciais.csv")
    cache_path = Path("registros/senado-metadados.jsonl")
    failure_path = Path("registros/falhas-senado.jsonl")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache = {}
    if cache_path.exists():
        for line in cache_path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            cache[item["numero"] + "/" + item["ano"]] = item
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    registros = []
    for i, row in enumerate(rows):
        if row["tipo"] == "Constituição":
            row["url_oficial"] = "https://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm"
            registros.append({"numero": row["numero"], "status": "fixada", "url": row["url_oficial"]})
            continue
        cache_key = row["numero"] + "/" + row["ano"]
        if cache_key in cache:
            result = cache[cache_key]
        else:
            result = None
            error = None
            for tentativa in range(1, 3):
                try:
                    result = buscar(row["tipo"], row["numero"], row["ano"])
                    break
                except Exception as exc:  # a falha fica registrada e não vira texto inventado
                    error = str(exc)
                    if tentativa == 1:
                        time.sleep(30)
            if result is None:
                failure = {"numero": row["numero"], "ano": row["ano"], "tipo": row["tipo"], "tentativas": 2, "erro": error, "data": datetime.now().isoformat(timespec="seconds")}
                with failure_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(failure, ensure_ascii=False) + "\n")
                print(f"FALHA={row['tipo']} {row['numero']}/{row['ano']}")
                continue
            result["numero"] = row["numero"]
            result["ano"] = row["ano"]
            with cache_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(result, ensure_ascii=False) + "\n")
        row["urn"] = result["urn"]
        row["data"] = result["data"]
        row["titulo"] = result["titulo"]
        row["url_oficial"] = result["url"]
        registros.append({"numero": row["numero"], "status": "resolvida", "url": result["url"]})
        if i < len(rows) - 1:
            time.sleep(1.05)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"RESOLVIDOS={sum(x['status'] == 'resolvida' for x in registros)}")
    print(f"CONSTITUICAO={sum(x['status'] == 'fixada' for x in registros)}")
    print(f"TOTAL={len(rows)}")


if __name__ == "__main__":
    main()
