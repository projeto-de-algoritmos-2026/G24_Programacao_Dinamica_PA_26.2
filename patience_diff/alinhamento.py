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


def reconstruir(sa, sb, L):
    """Segue o caminho pela tabela, de (0, 0) ate o canto, e monta o diff.

    Em cada celula (i, j) decide para onde andar:
      - linhas iguais            -> casa e anda na diagonal   (IGUAL)
      - senao, anda para o lado de maior valor:
          L[i+1][j] >= L[i][j+1] -> anda para baixo           (REMOVE)
          caso contrario         -> anda para a direita       (INSERE)
    Devolve tuplas (acao, i, j) com a celula onde a decisao foi tomada.
    """
    i = j = 0
    n, m = len(sa), len(sb)
    while i < n and j < m:
        if sa[i] == sb[j]:
            yield IGUAL, i, j
            i += 1
            j += 1
        elif L[i + 1][j] >= L[i][j + 1]:
            # empate: remove primeiro (mesma convencao do git: '-' antes de '+')
            yield REMOVE, i, j
            i += 1
        else:
            yield INSERE, i, j
            j += 1
    while i < n:
        yield REMOVE, i, j
        i += 1
    while j < m:
        yield INSERE, i, j
        j += 1


def _alinhar_intervalo(a, b, alo, ahi, blo, bhi, ops, ia=None, ib=None):
    """Acrescenta em `ops` o diff otimo do intervalo [alo, ahi) x [blo, bhi)."""
    if ia is None:
        ia, ib = _internar(a, b)
    sa, sb = ia[alo:ahi], ib[blo:bhi]
    L = lcs_tabela(sa, sb)
    for acao, i, j in reconstruir(sa, sb, L):
        if acao == INSERE:
            ops.append((INSERE, b[blo + j]))
        else:  # IGUAL e REMOVE usam a linha do arquivo antigo
            ops.append((acao, a[alo + i]))


def diff_alinhamento(a: list[str], b: list[str], aparar: bool = True):
    """Diff minimo entre as listas de linhas `a` (antigo) e `b` (novo).

    `aparar=True` pula antes o prefixo e o sufixo comuns, como o git faz.
    """
    ops = []
    alo, ahi, blo, bhi = 0, len(a), 0, len(b)
    sufixo = 0
    if aparar:
        prefixo, sufixo = aparar_extremos(a, b, alo, ahi, blo, bhi)
        ops.extend((IGUAL, a[k]) for k in range(prefixo))
        alo += prefixo
        blo += prefixo
        ahi -= sufixo
        bhi -= sufixo
    _alinhar_intervalo(a, b, alo, ahi, blo, bhi, ops)
    ops.extend((IGUAL, a[k]) for k in range(ahi, ahi + sufixo))
    return ops


def tamanho_lcs(a, b) -> int:
    """So o tamanho da LCS (usado nos testes)."""
    if not a or not b:
        return 0
    ia, ib = _internar(a, b)
    return lcs_tabela(ia, ib)[0][0]


# Acima disso a tabela da visualizacao nao cabe na tela.
LIMITE_LINHAS_TABELA = 24


def explicar_alinhamento(a, b):
    """Tabela da programacao dinamica passo a passo (o que a pagina desenha).

    Usa os arquivos INTEIROS, sem pular o prefixo e o sufixo comuns, para a
    tabela mostrar a recorrencia completa. Devolve:
      tabela   L[i][j] pronta, com (n+1) x (m+1) celulas;
      passos   a ordem em que as celulas sao preenchidas (de tras para a frente),
               com a regra usada e as celulas das quais cada valor depende;
      caminho  as decisoes da reconstrucao, de (0, 0) ate o canto.
    """
    n, m = len(a), len(b)
    if n > LIMITE_LINHAS_TABELA or m > LIMITE_LINHAS_TABELA:
        raise GrandeDemais(
            f"a tabela da demonstracao aceita ate {LIMITE_LINHAS_TABELA} linhas por arquivo"
        )
    ia, ib = _internar(a, b)
    L = lcs_tabela(ia, ib)
    tabela = [list(linha) for linha in L]

    passos = []
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            if ia[i] == ib[j]:
                passos.append({"i": i, "j": j, "valor": tabela[i][j],
                               "regra": "igual", "de": [[i + 1, j + 1]]})
            else:
                passos.append({"i": i, "j": j, "valor": tabela[i][j],
                               "regra": "maior", "de": [[i + 1, j], [i, j + 1]]})

    caminho = []
    for acao, i, j in reconstruir(ia, ib, L):
        destino = {IGUAL: (i + 1, j + 1), REMOVE: (i + 1, j), INSERE: (i, j + 1)}[acao]
        texto = b[j] if acao == INSERE else a[i]
        caminho.append({"acao": acao, "i": i, "j": j, "para": list(destino), "texto": texto})

    return {
        "antigo": a,
        "novo": b,
        "tabela": tabela,
        "passos": passos,
        "caminho": caminho,
        "tamanho_lcs": tabela[0][0],
    }
