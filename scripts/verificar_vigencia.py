from __future__ import annotations

import csv
import json
import re
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen


SIGLAS = {"lei": "LEI", "lei-complementar": "LCP", "decreto-lei": "DEL", "decreto": "DEC"}


def get_json(url: str) -> dict:
    req = Request(url, headers={"Accept": "application/json", "User-Agent": "leis-do-brasil/1.0"})
    with urlopen(req, timeout=45) as response:
        return json.load(response)


def main() -> int:
    rows = list(csv.DictReader(Path("dados/essenciais.csv").open(encoding="utf-8", newline="")))
    out = Path("registros/vigencia.jsonl")
    out.parent.mkdir(exist_ok=True)
    failures = []
    results = []
    for row in rows:
        try:
            if row["tipo"] == "Constituição":
                senate = None
                senate_ok = True
            else:
                sigla = SIGLAS[row["tipo"]]
                url = f"https://legis.senado.leg.br/dadosabertos/legislacao/{sigla}/{row['numero'].replace('.', '')}/{row['ano']}"
                senate = get_json(url).get("DetalheDocumento", {}).get("documentos", {}).get("documento", [])
                if isinstance(senate, dict):
                    senate = [senate]
                senate_ok = bool(senate)
            norms_url = f"https://normas.leg.br/api/public/normas?urn={row['urn']}&tipo_documento=maior-detalhe"
            metadata = get_json(norms_url)
            encodings = metadata.get("encoding", [])
            if isinstance(encodings, dict):
                encodings = [encodings]
            encodings = [item for item in encodings if isinstance(item, dict)]
            current = [x for x in encodings if x.get("version") == "Current" or x.get("additionalType") == "CompilacaoMonoVigenteNaCD"]
            text = (Path("acervo") / f"{row['slug']}.md").read_text(encoding="utf-8")
            body = text.split("\n---\n", 1)[1] if "\n---\n" in text else text
            revoked_markers = len(re.findall(r"(?mi)^(?:Art\.|§|Parágrafo).*revogad", body))
            senate_doc = senate[0] if senate else {}
            if not isinstance(senate_doc, dict):
                senate_doc = {}
            vides_for_rule = ((senate_doc.get("vides") or {}).get("vide", []))
            if isinstance(vides_for_rule, dict):
                vides_for_rule = [vides_for_rule]
            revogacao = next(
                (
                    item for item in vides_for_rule
                    if "revogação permanente da norma no todo" in str(item.get("comentario", "")).casefold()
                ),
                None,
            )
            revogacao_efetiva = None
            if revogacao:
                published = revogacao.get("datapub")
                if published:
                    effective_days = re.search(r"entra em vigor (\d+) dias", str(revogacao.get("nota", "")))
                    revogacao_efetiva = datetime.strptime(published, "%d/%m/%Y").date() + timedelta(
                        days=int(effective_days.group(1)) if effective_days else 0
                    )
            # Absence of a Current compilation is not evidence that a norm is
            # vigente.  Keep it unknown until an official source explicitly
            # confirms the current version; Senate relations alone do not
            # establish the complete vigency state.
            identificacao = senate_doc.get("identificacao") or {}
            if (identificacao.get("situacao") == "R") or (
                revogacao_efetiva and revogacao_efetiva <= date.today()
            ):
                situacao = "revogada"
            elif not current:
                situacao = "desconhecida"
            elif revoked_markers:
                situacao = "parcial"
            else:
                situacao = "vigente"
            vides = vides_for_rule
            if isinstance(vides, dict):
                vides = [vides]
            results.append({"urn": row["urn"], "senado_consultado": senate_ok, "senado_atualizado_em": senate_doc.get("dataAtualizacao"), "relacoes_senado": len(vides), "normas_current": bool(current), "vigencia_verificada_em": date.today().isoformat(), "situacao": situacao, "revogacao_por": (revogacao.get("nomeNormaPosterior") if revogacao else None), "revogacao_efetiva_em": (revogacao_efetiva.isoformat() if revogacao_efetiva else None), "fonte_vigencia": "Senado situacao/declaração explícita; normas.leg.br Current quando disponível"})
        except Exception as exc:
            failures.append({"urn": row["urn"], "erro": str(exc)})
        time.sleep(1.05)
    out.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in results) + ("\n" if results else ""), encoding="utf-8")
    print(f"VERIFICADAS={len(results)}")
    print(f"FALHAS={len(failures)}")
    print(f"VIGENTES={sum(x['situacao'] == 'vigente' for x in results)}")
    print(f"PARCIAIS={sum(x['situacao'] == 'parcial' for x in results)}")
    if failures:
        Path("registros/falhas-vigencia.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in failures) + "\n", encoding="utf-8")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
