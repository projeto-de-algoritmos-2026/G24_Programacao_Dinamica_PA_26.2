"""Linha de comando: compara dois arquivos.

    python3 -m patience_diff antigo.js novo.js
    python3 -m patience_diff antigo.js novo.js --algoritmo patience
"""

import argparse
import sys

from . import ALGORITMOS, dividir_linhas, metricas, unificado


def main(argv=None):
    p = argparse.ArgumentParser(prog="patience_diff", description="Diff por alinhamento e por patience")
    p.add_argument("antigo")
    p.add_argument("novo")
    p.add_argument("--algoritmo", choices=[*ALGORITMOS, "ambos"], default="ambos")
    p.add_argument("-U", "--contexto", type=int, default=3)
    args = p.parse_args(argv)

    with open(args.antigo, encoding="utf-8") as f:
        a = dividir_linhas(f.read())
    with open(args.novo, encoding="utf-8") as f:
        b = dividir_linhas(f.read())

    nomes = list(ALGORITMOS) if args.algoritmo == "ambos" else [args.algoritmo]
    for nome in nomes:
        ops = ALGORITMOS[nome](a, b)
        if len(nomes) > 1:
            print(f"########## {nome.upper()} {metricas(ops, args.contexto)}")
        sys.stdout.write(unificado(ops, args.contexto, args.antigo, args.novo))


if __name__ == "__main__":
    main()
