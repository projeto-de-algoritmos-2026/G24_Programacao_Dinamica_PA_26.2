"""Diff por ALINHAMENTO DE SEQUENCIAS (programacao dinamica da LCS).

E o mesmo alinhamento global da bioinformatica (Needleman-Wunsch) com um
esquema de custos especifico: casar duas linhas iguais vale 1, e nao existe
"substituicao" (uma linha diferente vira uma remocao + uma insercao).
Maximizar os casamentos e o mesmo que achar a Maior Subsequencia Comum (LCS),
e o diff resultante e minimo: nenhum outro remove + insere menos linhas.

Recorrencia (sobre os sufixos a[i:] e b[j:]):

    L[i][j] = 0                              se i == n ou j == m
    L[i][j] = L[i+1][j+1] + 1                se a[i] == b[j]
    L[i][j] = max(L[i+1][j], L[i][j+1])      caso contrario

Tempo O(n*m) e memoria O(n*m). O `git diff` padrao usa o algoritmo de Myers,
que acha um diff de mesmo tamanho em O((n+m)*D), onde D = numero de mudancas.
Os dois olham so para a QUANTIDADE de linhas casadas, nunca para QUAIS linhas
foram casadas, e e dai que vem o problema de legibilidade que o patience resolve.
"""

from __future__ import annotations

from array import array

from .modelo import IGUAL, REMOVE, INSERE, aparar_extremos

# Acima disso a tabela n*m fica pesada demais para Python puro (~100 MB).
LIMITE_CELULAS = 25_000_000


class GrandeDemais(ValueError):
    pass


def _internar(a, b):
    """Troca cada linha por um inteiro: comparar inteiros e muito mais rapido."""
    ids: dict[str, int] = {}
    ia = [ids.setdefault(x, len(ids)) for x in a]
    ib = [ids.setdefault(x, len(ids)) for x in b]
    return ia, ib


def lcs_tabela(a, b):
    """Monta a tabela L da programacao dinamica (uma linha `array` por i)."""
    n, m = len(a), len(b)
    if n * m > LIMITE_CELULAS:
        raise GrandeDemais(
            f"{n} x {m} = {n * m:,} celulas: grande demais para o alinhamento O(n*m)"
        )
    tipo = "H" if min(n, m) < 65_535 else "I"
    L = [array(tipo, bytes(array(tipo).itemsize * (m + 1))) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        ai = a[i]
        linha, prox = L[i], L[i + 1]
        for j in range(m - 1, -1, -1):
            if ai == b[j]:
                linha[j] = prox[j + 1] + 1
            else:
                x = prox[j]
                y = linha[j + 1]
                linha[j] = x if x >= y else y
    return L


