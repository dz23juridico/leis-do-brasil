#!/usr/bin/env python3
"""Congela o catálogo federal do Senado sem baixar o texto integral das normas."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = "https://legis.senado.leg.br/dadosabertos/legislacao/lista"
TIPOS = ("LEI", "LCP", "DEL", "DEC", "MP", "EC")


def fetch(tipo: str, ano: int) -> tuple[list[dict[str, object]], str, int]:
    url = ENDPOINT + "?" + urlencode({"tipo": tipo, "ano": ano})
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "leis-do-brasil/1.0"})
    with urlopen(request, timeout=45) as response:
        raw = response.read()
        payload = json.loads(raw.decode("utf-8"))
        response_hash = hashlib.sha256(raw).hexdigest()
        response_size = len(raw)
    documents = payload.get("ListaDocumento", {}).get("documentos", {}).get("documento", [])
    if isinstance(documents, dict):
        documents = [documents]
    result = []
    for item in documents:
        if not isinstance(item, dict) or not item.get("norma"):
            continue
        result.append({
            "senado_id": item.get("id", ""), "tipo_senado": tipo, "tipo_documento": item.get("tipo", ""),
            "numero": item.get("numero", ""), "norma": item.get("norma", ""),
            "nome": item.get("normaNome", ""), "ementa": item.get("ementa", ""),
            "data_assinatura": item.get("dataassinatura", ""), "ano": item.get("anoassinatura", ano),
            "apelido": item.get("apelido", ""), "url_detalhe": f"https://legis.senado.leg.br/dadosabertos/legislacao/{tipo}/{item.get('numero','')}/{item.get('anoassinatura', ano)}",
            "url_catalogo": ENDPOINT + "?" + urlencode({"tipo": tipo, "ano": ano}),
        })
    return result, response_hash, response_size


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inicio", type=int, default=1940)
    parser.add_argument("--fim", type=int, default=datetime.now().year)
    parser.add_argument("--tipos", nargs="+", default=list(TIPOS), choices=TIPOS)
    parser.add_argument("--intervalo", type=float, default=1.05)
    parser.add_argument("--saida", type=Path, default=ROOT / "dados/universo-federal.csv")
    parser.add_argument("--progresso", type=Path, default=ROOT / "registros/fase3-catalogo.jsonl")
    args = parser.parse_args()
    if args.fim < args.inicio:
        parser.error("--fim deve ser maior ou igual a --inicio")
    if args.intervalo < 1.0:
        parser.error("--intervalo deve ser >= 1.0 segundo")
    rows: dict[str, dict[str, object]] = {}
    errors: list[dict[str, object]] = []
    total = len(args.tipos) * (args.fim - args.inicio + 1)
    done = 0
    args.progresso.parent.mkdir(parents=True, exist_ok=True)
    with args.progresso.open("w", encoding="utf-8") as log:
        for tipo in args.tipos:
            for ano in range(args.inicio, args.fim + 1):
                started = datetime.now(timezone.utc).isoformat()
                url = ENDPOINT + "?" + urlencode({"tipo": tipo, "ano": ano})
                try:
                    found, response_hash, response_size = fetch(tipo, ano)
                    for item in found:
                        if not str(item["numero"]).strip() or not str(item["ano"]).isdigit():
                            raise ValueError("registro sem numero ou ano válido")
                        if str(item["norma"]) in rows and rows[str(item["norma"])] != item:
                            raise ValueError(f"colisão de norma: {item['norma']}")
                        rows[str(item["norma"])] = item
                    record = {"tipo": tipo, "ano": ano, "url": url, "status": "ok", "registros": len(found), "resposta_sha256": response_hash, "resposta_bytes": response_size, "consultado_em": started}
                except Exception as exc:
                    errors.append({"tipo": tipo, "ano": ano, "erro": str(exc)})
                    record = {"tipo": tipo, "ano": ano, "url": url, "status": "erro", "erro": str(exc), "consultado_em": started}
                log.write(json.dumps(record, ensure_ascii=False) + "\n")
                log.flush()
                done += 1
                print(f"PROGRESSO={done}/{total} TIPO={tipo} ANO={ano} REGISTROS={record.get('registros', 0)}", flush=True)
                if done < total:
                    time.sleep(max(0.0, args.intervalo))
    fields = ["senado_id", "tipo_senado", "tipo_documento", "numero", "norma", "nome", "ementa", "data_assinatura", "ano", "apelido", "url_detalhe", "url_catalogo"]
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.saida.with_suffix(args.saida.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader(); writer.writerows(sorted(rows.values(), key=lambda x: (str(x["tipo_senado"]), str(x["numero"]), str(x["norma"]))))
    temporary.replace(args.saida)
    digest = hashlib.sha256(args.saida.read_bytes()).hexdigest()
    print(f"CATALOGO_REGISTROS={len(rows)}")
    print(f"CONSULTAS={total}")
    print(f"FALHAS={len(errors)}")
    print(f"CSV={args.saida}")
    print(f"SHA256={digest}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
