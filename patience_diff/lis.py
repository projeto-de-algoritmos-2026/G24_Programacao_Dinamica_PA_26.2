"""Maior Subsequencia Crescente (LIS) pelo metodo da PACIENCIA (patience sorting).

O nome vem do jogo de cartas: as cartas chegam uma a uma e cada carta vai para
a pilha MAIS A ESQUERDA cujo topo e maior que ela; se nenhuma serve, abre uma
pilha nova a direita. Ao colocar uma carta, ela guarda um ponteiro para o topo
da pilha imediatamente a esquerda naquele momento.

Fatos que tornam o metodo correto e rapido:
  1. Os topos das pilhas estao sempre em ordem crescente, da esquerda para a
     direita. Por isso a pilha certa sai por BUSCA BINARIA: O(log n) por carta.
  2. O numero de pilhas no fim e exatamente o tamanho da LIS.
  3. Seguindo os ponteiros a partir do topo da ultima pilha, sai uma LIS.

Tempo total O(n log n), contra O(n^2) da programacao dinamica ingenua.
"""

from __future__ import annotations

from bisect import bisect_left


def lis_paciencia(valores, com_passos: bool = False):
    """Devolve os INDICES de uma maior subsequencia estritamente crescente.

    Com `com_passos=True` devolve tambem o historico para a visualizacao:
    (indices_da_lis, pilhas, passos), onde `pilhas` e a lista de pilhas
    (cada uma com os indices das cartas, de baixo para cima) e `passos`
    tem, para cada carta, em qual pilha ela caiu e para quem aponta.
    """
    topos: list = []        # valor do topo de cada pilha
    idx_topos: list = []    # indice (em `valores`) da carta no topo de cada pilha
    anterior = [-1] * len(valores)
    pilhas: list[list[int]] = []
    passos = []

    for k, v in enumerate(valores):
        p = bisect_left(topos, v)  # busca binaria: primeira pilha com topo >= v
        if p > 0:
            anterior[k] = idx_topos[p - 1]
        if p == len(topos):
            topos.append(v)
            idx_topos.append(k)
            pilhas.append([k])
        else:
            topos[p] = v
            idx_topos[p] = k
            pilhas[p].append(k)
        if com_passos:
            passos.append({"carta": k, "valor": v, "pilha": p, "aponta_para": anterior[k]})

    lis = []
    k = idx_topos[-1] if idx_topos else -1
    while k != -1:
        lis.append(k)
        k = anterior[k]
    lis.reverse()

    if com_passos:
        return lis, pilhas, passos
    return lis


def lis_ingenua(valores) -> int:
    """LIS por programacao dinamica O(n^2). So serve para conferir nos testes."""
    melhor = [1] * len(valores)
    for i in range(len(valores)):
        for j in range(i):
            if valores[j] < valores[i] and melhor[j] + 1 > melhor[i]:
                melhor[i] = melhor[j] + 1
    return max(melhor, default=0)
