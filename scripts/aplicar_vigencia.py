from __future__ import annotations

import json
from pathlib import Path


def parse(raw: str) -> tuple[list[str], str]:
    end = raw.find("\n---\n", 4)
    return raw[4:end].splitlines(), raw[end + 6:]


def main() -> None:
    evidence = {json.loads(line)["urn"]: json.loads(line) for line in Path("registros/vigencia.jsonl").read_text(encoding="utf-8").splitlines() if line}
    manifest = json.loads(Path("manifesto.json").read_text(encoding="utf-8"))
    for item in manifest["registros"]:
        evidence_item = evidence[item["urn"]]
        path = Path(item["arquivo"])
        lines, _ = parse(path.read_text(encoding="utf-8"))
        body = (Path("registros/oficial-normas") / f"{path.stem}.txt").read_text(encoding="utf-8")
        meta = {}
        order = []
        for line in lines:
            if ":" in line:
                key, value = line.split(":", 1)
                key = key.strip()
                meta[key] = value.strip()
                order.append(key)
        updates = {"status": evidence_item["situacao"], "situacao": evidence_item["situacao"], "vigencia_verificada_em": evidence_item["vigencia_verificada_em"], "fonte_vigencia": evidence_item["fonte_vigencia"], "senado_atualizado_em": evidence_item["senado_atualizado_em"], "relacoes_senado": evidence_item["relacoes_senado"]}
        for key, value in updates.items():
            if key not in order:
                order.append(key)
            meta[key] = json.dumps(value, ensure_ascii=False) if value is not None else "null"
        path.write_text("---\n" + "\n".join(f"{key}: {meta[key]}" for key in order) + "\n---\n\n" + body + "\n", encoding="utf-8")
        item["situacao"] = evidence_item["situacao"]
        item["vigencia_verificada_em"] = evidence_item["vigencia_verificada_em"]
        item["fonte_vigencia"] = evidence_item["fonte_vigencia"]
    manifest["vigencia"] = {"verificadas": len(evidence), "vigentes": sum(x["situacao"] == "vigente" for x in evidence.values()), "parciais": sum(x["situacao"] == "parcial" for x in evidence.values()), "metodo": "compilação Current do normas.leg.br + relações do Senado; marcador explícito de artigo/parágrafo revogado gera parcial"}
    Path("manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"APLICADAS={len(evidence)}")
    print(f"VIGENTES={manifest['vigencia']['vigentes']}")
    print(f"PARCIAIS={manifest['vigencia']['parciais']}")


if __name__ == "__main__":
    main()
