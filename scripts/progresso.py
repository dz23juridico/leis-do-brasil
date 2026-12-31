#!/usr/bin/env python3
"""Calcula o progresso do GOAL V4 a partir de progresso.json.

Uma etapa só soma quando estado=passou e possui prova com código de saída zero.
O script não infere progresso por arquivos existentes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def carregar(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def calcular(data: dict) -> tuple[int, dict[int, tuple[float, float]]]:
    fases: dict[int, tuple[float, float]] = {}
    pesos_fase = {int(k): float(v) for k, v in data["pesos_fase"].items()}
    for etapa in data["etapas"]:
        fase = int(etapa["fase"])
        atual, total_etapas = fases.get(fase, (0.0, 0.0))
        total_etapas += float(etapa["peso"])
        if etapa.get("estado") == "passou":
            prova = etapa.get("prova", {})
            if prova.get("codigo_de_saida") == 0 and prova.get("arquivo_de_saida"):
                atual += float(etapa["peso"])
        fases[fase] = atual, total_etapas
    total = sum(pesos_fase[fase] * atual / total_etapas for fase, (atual, total_etapas) in fases.items() if total_etapas)
    return int(total // 1), fases


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arquivo", type=Path, default=Path("progresso.json"))
    parser.add_argument("--reexecutar", action="store_true", help="reservado para as provas da etapa")
    args = parser.parse_args()
    data = carregar(args.arquivo)
    total, fases = calcular(data)
    pesos = {int(k): float(v) for k, v in data["pesos_fase"].items()}
    print(f"PROGRESSO DO PROJETO: {total}%")
    for fase in sorted(pesos):
        atual, total_etapas = fases.get(fase, (0.0, 0.0))
        pct = 100 * atual / total_etapas if total_etapas else 0.0
        print(f"Fase {fase}: {pct:.2f}% ({atual:g}/{total_etapas:g})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
