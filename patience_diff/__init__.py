"""Patience Diff x Alinhamento: projeto de Projeto de Algoritmos.

Uso rapido:

    from patience_diff import diff_alinhamento, diff_patience, dividir_linhas
    ops = diff_patience(dividir_linhas(antigo), dividir_linhas(novo))
"""

from .alinhamento import diff_alinhamento, explicar_alinhamento, tamanho_lcs
from .lis import lis_paciencia
from .modelo import dividir_linhas, metricas, unificado, validar
from .patience import diff_patience, explicar

ALGORITMOS = {
    "alinhamento": diff_alinhamento,
    "patience": diff_patience,
}

__all__ = [
    "ALGORITMOS",
    "diff_alinhamento",
    "diff_patience",
    "dividir_linhas",
    "explicar",
    "explicar_alinhamento",
    "lis_paciencia",
    "metricas",
    "tamanho_lcs",
    "unificado",
    "validar",
]
