"""Leitor e construtor do acervo jurídico SQLite da Fase 2."""

from .core import (
    Acervo,
    BuildResult,
    abrir_banco,
    build_database,
    buscar,
    conferir_citacao,
    obter_dispositivo,
    redacao_em,
)

__all__ = [
    "Acervo",
    "BuildResult",
    "abrir_banco",
    "build_database",
    "buscar",
    "conferir_citacao",
    "obter_dispositivo",
    "redacao_em",
]
