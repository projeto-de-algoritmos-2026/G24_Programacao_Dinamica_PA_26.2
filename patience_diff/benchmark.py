"""Experimento de desempenho: tempo e memoria x tamanho do arquivo.

Gera arquivos sinteticos parecidos com codigo (funcoes com nome unico, corpo
com linhas repetidas, muitas chaves e linhas vazias), aplica edicoes aleatorias
e mede os dois algoritmos. Tudo com semente fixa, entao o resultado e
reproduzivel.

Tres series:
  - alinhamento: O(n*m), esperado crescer como n^2;
  - patience: esperado crescer quase como n log n;
  - patience (pior caso): arquivo SEM linhas unicas, o patience nao acha
    ancoras e cai inteiro no alinhamento. Mostra o limite do metodo.
"""

from __future__ import annotations

import json
import platform
import random
import sys
import time
import tracemalloc

from .alinhamento import diff_alinhamento
from .modelo import validar
from .patience import diff_patience

CORPO = [
    "total += item.valor;",
    "if (item.ativo) {",
    "}",
    "",
    "return total;",
    "let total = 0;",
    "for (const item of lista) {",
    "console.log(item);",
    "i++;",
    "} else {",
]


def gerar_arquivo(n_linhas: int, semente: int = 42) -> list[str]:
    rnd = random.Random(semente)
    linhas: list[str] = []
    k = 0
    while len(linhas) < n_linhas:
        k += 1
        linhas.append(f"function funcao{k}(x{k}) {{")
        for _ in range(rnd.randint(3, 12)):
            if rnd.random() < 0.25:
                linhas.append(f"    const v{k}_{rnd.randint(0, 10**6)} = calcular(x{k});")
            else:
                linhas.append("    " + rnd.choice(CORPO))
        linhas.append("}")
        linhas.append("")
    return linhas[:n_linhas]


def gerar_sem_unicas(n_linhas: int, semente: int = 42) -> list[str]:
    """Pior caso do patience: todas as linhas se repetem."""
    rnd = random.Random(semente)
    vocab = ["{", "}", "", "return 0;", "i++;", "x = y;"]
    return [rnd.choice(vocab) for _ in range(n_linhas)]


def mutar(linhas: list[str], taxa: float = 0.05, semente: int = 7) -> list[str]:
    """Aplica edicoes aleatorias em ~`taxa` das linhas (remove, insere ou altera)."""
    rnd = random.Random(semente)
    saida = []
    for linha in linhas:
        r = rnd.random()
        if r < taxa / 3:
            continue  # remove
        if r < 2 * taxa / 3:
            saida.append(linha + " // alterada")  # altera
            continue
        saida.append(linha)
        if r < taxa:
            saida.append(f"    novaLinha({rnd.randint(0, 10**6)});")  # insere
    return saida


def medir(funcao, a, b, memoria: bool = True) -> dict:
    t0 = time.perf_counter()
    ops = funcao(a, b)
    ms = (time.perf_counter() - t0) * 1000
    assert validar(a, b, ops), "diff invalido!"
    kb = None
    if memoria:
        tracemalloc.start()
        funcao(a, b)
        _, pico = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        kb = pico / 1024
    return {"ms": round(ms, 3), "kb": round(kb, 1) if kb is not None else None}


TAMANHOS = {
    "completo": {
        "alinhamento": [100, 200, 400, 800, 1200, 1600, 2000],
        "patience": [100, 200, 400, 800, 1600, 3200, 6400, 12800, 25600],
        "pior": [100, 200, 400, 800, 1200, 1600],
    },
    "rapido": {
        "alinhamento": [100, 200, 400, 800],
        "patience": [100, 200, 400, 800, 1600, 3200, 6400],
        "pior": [100, 200, 400, 800],
    },
}


def rodar(modo: str = "rapido", memoria: bool = True, progresso=None) -> dict:
    tam = TAMANHOS[modo]
    series = []

    def serie(nome, algoritmo, funcao, gerador, tamanhos):
        pontos = []
        for n in tamanhos:
            a = gerador(n)
            b = mutar(a)
            r = medir(funcao, a, b, memoria)
            pontos.append({"linhas": n, **r})
            if progresso:
                progresso(f"{nome}: {n} linhas em {r['ms']:.1f} ms")
        series.append({"nome": nome, "algoritmo": algoritmo, "pontos": pontos})

    serie("Alinhamento (LCS)", "alinhamento", diff_alinhamento, gerar_arquivo, tam["alinhamento"])
    serie("Patience (LIS)", "patience", diff_patience, gerar_arquivo, tam["patience"])
    serie("Patience, pior caso (sem linhas unicas)", "patience", diff_patience, gerar_sem_unicas, tam["pior"])

    return {
        "modo": modo,
        "taxa_de_edicao": 0.05,
        "python": sys.version.split()[0],
        "maquina": f"{platform.system()} {platform.machine()}",
        "series": series,
    }


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Benchmark alinhamento x patience")
    p.add_argument("--modo", choices=TAMANHOS, default="completo")
    p.add_argument("--sem-memoria", action="store_true")
    p.add_argument("--saida", default="resultados/benchmark.json")
    args = p.parse_args()
    res = rodar(args.modo, not args.sem_memoria, progresso=print)
    with open(args.saida, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(f"salvo em {args.saida}")
