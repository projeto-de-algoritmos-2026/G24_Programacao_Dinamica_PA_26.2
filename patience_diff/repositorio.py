"""Experimento com historico real: roda os dois algoritmos em commits de um repositorio git.

Para cada commit (sem merges) e cada arquivo de texto MODIFICADO, pega a versao
antes e depois, roda alinhamento e patience e anota tempo e metricas de
legibilidade. Tambem confere os numeros contra o proprio git:

  - alinhamento x `git diff --minimal` (os dois sao diffs minimos, entao a
    quantidade de linhas removidas + inseridas tem que bater);
  - patience x `git diff --patience`.

Uso:
    python3 -m patience_diff.repositorio /caminho/do/repo --commits 200
"""

from __future__ import annotations

import json
import subprocess
import time

from .alinhamento import GrandeDemais, diff_alinhamento
from .modelo import dividir_linhas, metricas
from .patience import diff_patience


def _git(repo, *args, binario=False):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, check=True)
    return r.stdout if binario else r.stdout.decode("utf-8", "replace")


def _conteudo(repo, rev, caminho):
    try:
        dados = _git(repo, "show", f"{rev}:{caminho}", binario=True)
    except subprocess.CalledProcessError:
        return None
    if b"\0" in dados:
        return None  # binario
    try:
        return dados.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _numstat(repo, commit, caminho, *flags):
    saida = _git(repo, "diff", "--numstat", "--no-renames", "--no-ext-diff", *flags,
                 f"{commit}^", commit, "--", caminho).strip()
    if not saida:
        return None
    ins, rem, _ = saida.split("\t", 2)
    if ins == "-":
        return None
    return int(rem), int(ins)


def analisar(repo: str, n_commits: int = 100, max_linhas: int = 5000,
             conferir_git: bool = True, progresso=None) -> dict:
    commits = _git(repo, "log", "--no-merges", f"-n{n_commits}", "--format=%H").split()
    arquivos = []
    for c in commits:
        try:
            nomes = _git(repo, "diff-tree", "-r", "--no-commit-id", "--no-renames",
                         "--diff-filter=M", "--name-only", c).split("\n")
        except subprocess.CalledProcessError:
            continue  # commit raiz
        for caminho in filter(None, nomes):
            antes, depois = _conteudo(repo, f"{c}^", caminho), _conteudo(repo, c, caminho)
            if antes is None or depois is None:
                continue
            a, b = dividir_linhas(antes), dividir_linhas(depois)
            if max(len(a), len(b)) > max_linhas:
                continue
            item = {"commit": c[:10], "arquivo": caminho, "linhas": max(len(a), len(b))}
            try:
                for nome, f in (("alinhamento", diff_alinhamento), ("patience", diff_patience)):
                    t0 = time.perf_counter()
                    ops = f(a, b)
                    item[nome] = {**metricas(ops), "ms": round((time.perf_counter() - t0) * 1000, 3)}
            except GrandeDemais:
                continue
            if conferir_git:
                item["git_minimal"] = _numstat(repo, c, caminho, "--minimal")
                item["git_patience"] = _numstat(repo, c, caminho, "--patience")
            arquivos.append(item)
        if progresso:
            progresso(f"commit {c[:10]}: {len(arquivos)} arquivos ate agora")
    return {"repositorio": repo, "commits": len(commits), "arquivos": arquivos, "resumo": resumir(arquivos)}


def resumir(arquivos: list[dict]) -> dict:
    n = len(arquivos)
    if n == 0:
        return {"arquivos": 0}

    def mudancas(m):
        return m["removidas"] + m["inseridas"]

    diferentes = [x for x in arquivos if
                  (x["alinhamento"]["blocos_de_mudanca"], x["alinhamento"]["casamentos_espurios"], mudancas(x["alinhamento"]))
                  != (x["patience"]["blocos_de_mudanca"], x["patience"]["casamentos_espurios"], mudancas(x["patience"]))]
    menos_blocos = sum(1 for x in arquivos if x["patience"]["blocos_de_mudanca"] < x["alinhamento"]["blocos_de_mudanca"])
    mais_blocos = sum(1 for x in arquivos if x["patience"]["blocos_de_mudanca"] > x["alinhamento"]["blocos_de_mudanca"])
    maior_diff = sum(1 for x in arquivos if mudancas(x["patience"]) > mudancas(x["alinhamento"]))

    def concordancia(chave, alg):
        comparaveis = [x for x in arquivos if x.get(chave)]
        if not comparaveis:
            return None
        ok = sum(1 for x in comparaveis
                 if (x[alg]["removidas"], x[alg]["inseridas"]) == tuple(x[chave]))
        return {"comparados": len(comparaveis), "iguais": ok, "pct": round(100 * ok / len(comparaveis), 1)}

    return {
        "arquivos": n,
        "diffs_diferentes": len(diferentes),
        "patience_com_menos_blocos": menos_blocos,
        "patience_com_mais_blocos": mais_blocos,
        "patience_maior_que_minimo": maior_diff,
        "espurios_alinhamento": sum(x["alinhamento"]["casamentos_espurios"] for x in arquivos),
        "espurios_patience": sum(x["patience"]["casamentos_espurios"] for x in arquivos),
        "ms_alinhamento": round(sum(x["alinhamento"]["ms"] for x in arquivos), 1),
        "ms_patience": round(sum(x["patience"]["ms"] for x in arquivos), 1),
        "confere_git_minimal": concordancia("git_minimal", "alinhamento"),
        "confere_git_patience": concordancia("git_patience", "patience"),
    }


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Alinhamento x patience no historico de um repositorio git")
    p.add_argument("repo")
    p.add_argument("--commits", type=int, default=100)
    p.add_argument("--max-linhas", type=int, default=5000)
    p.add_argument("--sem-git", action="store_true", help="nao conferir contra o git diff")
    p.add_argument("--saida", default="resultados/repositorio.json")
    args = p.parse_args()
    res = analisar(args.repo, args.commits, args.max_linhas, not args.sem_git, progresso=print)
    with open(args.saida, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res["resumo"], ensure_ascii=False, indent=2))
    print(f"salvo em {args.saida}")
