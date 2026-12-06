"""Testes automaticos. Rodar da raiz do projeto:

    python3 -m unittest -v
"""

import os
import random
import shutil
import subprocess
import tempfile
import unittest

from patience_diff import diff_alinhamento, diff_patience, dividir_linhas, explicar_alinhamento, metricas, unificado, validar
from patience_diff.benchmark import gerar_arquivo, mutar
from patience_diff.exemplos import EXEMPLOS
from patience_diff.lis import lis_ingenua, lis_paciencia
from patience_diff.alinhamento import GrandeDemais
from patience_diff.modelo import IGUAL


def lcs_referencia(a, b):
    """LCS por prefixos, com duas linhas de tabela (formulacao independente da do projeto)."""
    ant = [0] * (len(b) + 1)
    for x in a:
        atual = [0]
        for j, y in enumerate(b):
            atual.append(ant[j] + 1 if x == y else max(ant[j + 1], atual[j]))
        ant = atual
    return ant[-1]


def aleatorio(rnd, n, alfabeto):
    return [rnd.choice(alfabeto) for _ in range(n)]


class TesteLIS(unittest.TestCase):
    def test_tamanho_igual_ao_metodo_ingenuo(self):
        rnd = random.Random(1)
        for _ in range(500):
            v = [rnd.randint(0, 30) for _ in range(rnd.randint(0, 40))]
            idx = lis_paciencia(v)
            self.assertEqual(len(idx), lis_ingenua(v))
            # os indices sao crescentes e os valores estritamente crescentes
            self.assertEqual(idx, sorted(idx))
            self.assertTrue(all(v[idx[k]] < v[idx[k + 1]] for k in range(len(idx) - 1)))

    def test_numero_de_pilhas_e_o_tamanho_da_lis(self):
        v = [9, 4, 6, 2, 8, 3, 7, 5, 1]
        lis, pilhas, _ = lis_paciencia(v, com_passos=True)
        self.assertEqual(len(pilhas), len(lis))
        self.assertEqual(len(lis), 3)


class TesteDiffs(unittest.TestCase):
    def casos(self):
        rnd = random.Random(2)
        for _ in range(300):
            alfabeto = list("abcde{}") + [""]
            a = aleatorio(rnd, rnd.randint(0, 25), alfabeto)
            b = aleatorio(rnd, rnd.randint(0, 25), alfabeto)
            yield a, b
        for s in range(20):
            a = gerar_arquivo(150, semente=s)
            yield a, mutar(a, 0.1, semente=s)

    def test_diffs_sao_validos(self):
        for a, b in self.casos():
            self.assertTrue(validar(a, b, diff_alinhamento(a, b)))
            self.assertTrue(validar(a, b, diff_patience(a, b)))

    def test_alinhamento_e_minimo(self):
        for a, b in self.casos():
            iguais = sum(1 for t, _ in diff_alinhamento(a, b) if t == IGUAL)
            self.assertEqual(iguais, lcs_referencia(a, b))

    def test_patience_nunca_casa_mais_que_a_lcs(self):
        for a, b in self.casos():
            iguais = sum(1 for t, _ in diff_patience(a, b) if t == IGUAL)
            self.assertLessEqual(iguais, lcs_referencia(a, b))

    def test_casos_de_borda(self):
        for a, b in [([], []), (["x"], []), ([], ["x"]), (["x"], ["x"]), (["x", "y"], ["y", "x"])]:
            self.assertTrue(validar(a, b, diff_alinhamento(a, b)))
            self.assertTrue(validar(a, b, diff_patience(a, b)))

    def test_exemplo_classico_patience_e_mais_legivel(self):
        ex = EXEMPLOS[0]
        a, b = dividir_linhas(ex["antigo"]), dividir_linhas(ex["novo"])
        m_ali, m_pat = metricas(diff_alinhamento(a, b)), metricas(diff_patience(a, b))
        # mesmo tamanho de diff...
        self.assertEqual(m_ali["iguais"], m_pat["iguais"])
        # ...mas o patience mostra menos blocos e nenhum casamento espurio
        self.assertLess(m_pat["blocos_de_mudanca"], m_ali["blocos_de_mudanca"])
        self.assertEqual(m_pat["casamentos_espurios"], 0)


class TesteTabela(unittest.TestCase):
    """A tabela da demonstracao tem que ser exatamente a que o algoritmo usa."""

    def pares(self):
        rnd = random.Random(3)
        for _ in range(200):
            alfabeto = list("abcde{}") + [""]
            yield aleatorio(rnd, rnd.randint(0, 12), alfabeto), aleatorio(rnd, rnd.randint(0, 12), alfabeto)

    def test_valor_do_canto_e_a_lcs(self):
        for a, b in self.pares():
            self.assertEqual(explicar_alinhamento(a, b)["tamanho_lcs"], lcs_referencia(a, b))

    def test_cada_celula_segue_a_recorrencia(self):
        for a, b in self.pares():
            e = explicar_alinhamento(a, b)
            T = e["tabela"]
            self.assertEqual(len(e["passos"]), len(a) * len(b))
            for p in e["passos"]:
                i, j = p["i"], p["j"]
                if p["regra"] == "igual":
                    self.assertEqual(a[i], b[j])
                    self.assertEqual(T[i][j], T[i + 1][j + 1] + 1)
                else:
                    self.assertNotEqual(a[i], b[j])
                    self.assertEqual(T[i][j], max(T[i + 1][j], T[i][j + 1]))

    def test_caminho_e_o_mesmo_diff_do_alinhamento(self):
        for a, b in self.pares():
            e = explicar_alinhamento(a, b)
            ops = [(c["acao"], c["texto"]) for c in e["caminho"]]
            self.assertTrue(validar(a, b, ops))
            self.assertEqual(ops, diff_alinhamento(a, b, aparar=False))
            self.assertEqual(sum(1 for t, _ in ops if t == IGUAL), e["tamanho_lcs"])

    def test_arquivo_grande_demais_e_recusado(self):
        with self.assertRaises(GrandeDemais):
            explicar_alinhamento(["x"] * 100, ["y"])


@unittest.skipUnless(shutil.which("git"), "git nao instalado")
class TesteContraGit(unittest.TestCase):
    """Compara a saida com o `git diff --no-index` de verdade."""

    def git_diff(self, a, b, *flags):
        with tempfile.TemporaryDirectory() as d:
            pa, pb = os.path.join(d, "a"), os.path.join(d, "b")
            with open(pa, "w") as f:
                f.write("".join(x + "\n" for x in a))
            with open(pb, "w") as f:
                f.write("".join(x + "\n" for x in b))
            r = subprocess.run(["git", "diff", "--no-index", "--no-color", "--no-ext-diff", *flags, pa, pb],
                               capture_output=True, text=True)
        linhas = r.stdout.split("\n")
        # descarta o cabecalho (diff --git, index, ---, +++), fica dos hunks em diante
        inicio = next((k for k, l in enumerate(linhas) if l.startswith("@@")), len(linhas))
        return "\n".join(linhas[inicio:]).strip()

    def nosso(self, ops):
        return "\n".join(unificado(ops).split("\n")[2:]).strip()

    def test_exemplo_classico_igual_ao_git(self):
        ex = EXEMPLOS[0]
        a, b = dividir_linhas(ex["antigo"]), dividir_linhas(ex["novo"])
        self.assertEqual(self.nosso(diff_patience(a, b)), self.git_diff(a, b, "--patience"))
        self.assertEqual(self.nosso(diff_alinhamento(a, b)), self.git_diff(a, b, "--minimal"))

    def test_patience_tem_o_mesmo_tamanho_que_o_git(self):
        for s in range(15):
            a = gerar_arquivo(300, semente=s)
            b = mutar(a, 0.08, semente=100 + s)
            nosso = metricas(diff_patience(a, b))
            git = self.git_diff(a, b, "--patience").split("\n")
            rem = sum(1 for l in git if l.startswith("-"))
            ins = sum(1 for l in git if l.startswith("+"))
            self.assertEqual((nosso["removidas"], nosso["inseridas"]), (rem, ins), f"semente {s}")


if __name__ == "__main__":
    unittest.main()
