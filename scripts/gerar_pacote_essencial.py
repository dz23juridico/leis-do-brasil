from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path


def yaml(value) -> str:
    if value is None:
        return "null"
    return json.dumps(str(value), ensure_ascii=False)


def main() -> None:
    rows = list(csv.DictReader(Path("dados/essenciais.csv").open(encoding="utf-8", newline="")))
    logs = {}
    for line in Path("registros/coleta-oficial-normas.jsonl").read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        if item.get("status") == "ok":
            logs[item["urn"]] = item
    if len(rows) != 105 or len(logs) != 105:
        raise SystemExit(f"esperado=105 catalogo={len(rows)} oficiais={len(logs)}")
    out = Path("acervo")
    out.mkdir(exist_ok=True)
    manifest_rows = []
    seen = set()
    for row in rows:
        urn = row["urn"]
        if urn in seen or urn not in logs:
            raise SystemExit(f"URN inválida ou duplicada: {urn}")
        seen.add(urn)
        item = logs[urn]
        txt_path = Path("registros/oficial-normas") / f"{row['slug']}.txt"
        text = txt_path.read_text(encoding="utf-8")
        articles = len(re.findall(r"(?m)^Art\.\s*\d+", text))
        if articles == 0:
            raise SystemExit(f"sem artigo: {urn}")
        body_hash = hashlib.sha256(text.encode()).hexdigest()
        metadata = {
            "urn": urn, "esfera": "federal", "ente": "União", "orgao": "Congresso Nacional / fonte oficial",
            "tipo": row["tipo"], "numero": row["numero"], "data": row["data"], "status": "desconhecida",
            "selo": "conferida", "vigencia_verificada_em": None, "fonte": "normas.leg.br",
            "url_oficial": f"https://normas.leg.br/?urn={urn}", "licenca": item["license"],
            "credito_exigido": "Creative Commons Attribution 4.0 International", "restricao": "conferir termos da fonte",
            "coletado_em": item["coletado_em"], "sha256": body_hash, "sha256_bruto": item["sha256"],
            "texto_sha256": item["text_sha256"], "artigos": articles, "versao_acervo": "fase1-normas-leg-br-2026-12-30",
        }
        front = "---\n" + "\n".join(f"{key}: {yaml(value)}" for key, value in metadata.items()) + "\n---\n\n"
        (out / f"{row['slug']}.md").write_text(front + text + "\n", encoding="utf-8")
        manifest_rows.append({"urn": urn, "arquivo": f"acervo/{row['slug']}.md", "sha256": body_hash, "sha256_bruto": item["sha256"], "artigos": articles, "selo": "conferida", "situacao": "desconhecida", "fonte": "normas.leg.br", "url_oficial": metadata["url_oficial"], "licenca": item["license"], "coletado_em": item["coletado_em"]})
    manifest = {"schema": "dz23.acervo.v4.manifesto.v1", "versao": "fase1-normas-leg-br-2026-12-30", "normas": len(manifest_rows), "arquivos": len(manifest_rows), "artigos": sum(x["artigos"] for x in manifest_rows), "fontes": {"normas.leg.br": len(manifest_rows)}, "registros": manifest_rows}
    Path("manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"NORMAS={len(manifest_rows)}")
    print(f"ARQUIVOS={len(manifest_rows)}")
    print(f"ARTIGOS={manifest['artigos']}")
    print("DUPLICATAS=0")


if __name__ == "__main__":
    main()
