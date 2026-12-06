"""Diff PATIENCE (Bram Cohen, 2005), o mesmo do `git diff --patience`.

Ideia: antes de pensar em "quantas" linhas casar, decidir QUAIS linhas sao
confiaveis para servir de ancora. Uma linha que aparece UMA unica vez no
arquivo antigo e UMA unica vez no novo (ex.: `function calcularFrete(pedido) {`)
quase certamente e "a mesma linha". Ja `}` ou uma linha vazia aparecem dezenas
de vezes e nao dizem nada.

Passos, para cada intervalo [alo, ahi) x [blo, bhi):
  1. Pula o prefixo e o sufixo comuns.
  2. Separa as linhas UNICAS nos dois lados e lista os pares
     (posicao no antigo, posicao no novo), em ordem de posicao no antigo.
  3. Escolhe as ancoras com a LIS das posicoes no novo: o maior conjunto de
     pares que aparece na mesma ordem nos dois arquivos (lis.py).
  4. Repete tudo recursivamente em cada lacuna entre ancoras consecutivas.
  5. Se uma lacuna nao tem nenhuma linha unica, cai para o alinhamento
     classico (alinhamento.py), que e minimo dentro da lacuna. O git cai para
     o Myers com heuristicas, que nao garante o minimo: por isso, em casos
     raros, o diff do git pode ter um tamanho um pouco diferente do nosso.

Custo: O(n log n) para achar as ancoras, mais o custo das lacunas que caem no
alinhamento. Em codigo real as lacunas sao pequenas, entao fica bem mais rapido
que o alinhamento puro. No pior caso (nenhuma linha unica) vira o alinhamento.

O resultado NAO e necessariamente minimo: as vezes o patience mostra uma ou
duas linhas a mais como mudadas, em troca de um diff que respeita a estrutura
do codigo. Esse e o ponto central do projeto.
"""

from __future__ import annotations

from .alinhamento import _alinhar_intervalo, _internar
from .lis import lis_paciencia
from .modelo import IGUAL, REMOVE, INSERE, aparar_extremos


def ancoras_unicas(ia, ib, alo, ahi, blo, bhi):
    """Pares (i, j) de linhas que aparecem exatamente uma vez em cada lado."""
    cont: dict[int, list] = {}  # id -> [qtd no antigo, pos no antigo, qtd no novo, pos no novo]
    for i in range(alo, ahi):
        c = cont.get(ia[i])
        if c is None:
            cont[ia[i]] = [1, i, 0, -1]
        else:
            c[0] += 1
    for j in range(blo, bhi):
        c = cont.get(ib[j])
        if c is not None:
            c[2] += 1
            c[3] = j
    pares = [(c[1], c[3]) for c in cont.values() if c[0] == 1 and c[2] == 1]
    pares.sort()
    return pares


def escolher_ancoras(ia, ib, alo, ahi, blo, bhi, com_passos=False):
    """Linhas unicas + LIS: devolve as ancoras do intervalo (e o historico, se pedido)."""
    pares = ancoras_unicas(ia, ib, alo, ahi, blo, bhi)
    if com_passos:
        lis, pilhas, passos = lis_paciencia([j for _, j in pares], com_passos=True)
        return [pares[k] for k in lis], pares, lis, pilhas, passos
    lis = lis_paciencia([j for _, j in pares])
    return [pares[k] for k in lis]


def diff_patience(a: list[str], b: list[str]):
    ia, ib = _internar(a, b)
    ops = []
    # Pilha explicita de tarefas (no lugar de recursao, para nao estourar a
    # pilha do Python em arquivos grandes). Tarefas sao processadas em ordem
    # LIFO, por isso entram ao contrario.
    tarefas = [("intervalo", 0, len(a), 0, len(b))]
    while tarefas:
        t = tarefas.pop()
        if t[0] == "iguais":
            _, i0, i1 = t
            ops.extend((IGUAL, a[k]) for k in range(i0, i1))
            continue

        _, alo, ahi, blo, bhi = t
        prefixo, sufixo = aparar_extremos(ia, ib, alo, ahi, blo, bhi)
        ops.extend((IGUAL, a[k]) for k in range(alo, alo + prefixo))
        alo += prefixo
        blo += prefixo
        ahi -= sufixo
        bhi -= sufixo
        depois = ("iguais", ahi, ahi + sufixo)

        if alo == ahi or blo == bhi:
            ops.extend((REMOVE, a[k]) for k in range(alo, ahi))
            ops.extend((INSERE, b[k]) for k in range(blo, bhi))
            tarefas.append(depois)
            continue

        ancoras = escolher_ancoras(ia, ib, alo, ahi, blo, bhi)
        if not ancoras:
            _alinhar_intervalo(a, b, alo, ahi, blo, bhi, ops, ia, ib)
            tarefas.append(depois)
            continue

        # Monta a sequencia: lacuna, ancora, lacuna, ancora, ..., lacuna final.
        sequencia = []
        pa, pb = alo, blo
        for i, j in ancoras:
            sequencia.append(("intervalo", pa, i, pb, j))
            sequencia.append(("iguais", i, i + 1))
            pa, pb = i + 1, j + 1
        sequencia.append(("intervalo", pa, ahi, pb, bhi))
        sequencia.append(depois)
        tarefas.extend(reversed(sequencia))
    return ops


def explicar(a: list[str], b: list[str]):
    """Mostra o primeiro nivel do patience (o que a pagina desenha na aba LIS).

    Devolve as linhas unicas, as pilhas da paciencia e as ancoras escolhidas.
    """
    ia, ib = _internar(a, b)
    prefixo, sufixo = aparar_extremos(ia, ib, 0, len(a), 0, len(b))
    alo, blo = prefixo, prefixo
    ahi, bhi = len(a) - sufixo, len(b) - sufixo
    ancoras, pares, lis, pilhas, passos = escolher_ancoras(
        ia, ib, alo, ahi, blo, bhi, com_passos=True
    )
    return {
        "prefixo_comum": prefixo,
        "sufixo_comum": sufixo,
        "pares": [{"i": i, "j": j, "texto": a[i]} for i, j in pares],
        "lis": lis,
        "pilhas": pilhas,
        "passos": passos,
        "ancoras": [{"i": i, "j": j, "texto": a[i]} for i, j in ancoras],
    }
