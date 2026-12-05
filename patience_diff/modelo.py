"""Representacao comum de um diff (script de edicao) e funcoes auxiliares.

Um diff e uma lista de operacoes, na ordem em que aparecem nos arquivos:

    ('=', linha)   a linha esta nos dois arquivos (casada)
    ('-', linha)   a linha so existe no arquivo antigo (removida)
    ('+', linha)   a linha so existe no arquivo novo (inserida)

Os dois algoritmos do projeto (alinhamento e patience) devolvem esse mesmo
formato, o que permite comparar, formatar e validar os resultados do mesmo jeito.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict

IGUAL, REMOVE, INSERE = "=", "-", "+"


def dividir_linhas(texto: str) -> list[str]:
    """Divide o texto em linhas como o git faz: so por '\\n'.

    A quebra final do arquivo nao gera uma linha vazia extra. Um '\\r' de
    arquivos Windows continua dentro da linha, igual ao git.
    """
    if texto == "":
        return []
    linhas = texto.split("\n")
    if linhas[-1] == "":
        linhas.pop()
    return linhas


def aparar_extremos(a, b, alo, ahi, blo, bhi):
    """Pula o prefixo e o sufixo comuns do intervalo [alo, ahi) x [blo, bhi).

    Devolve (prefixo, sufixo): quantas linhas iguais existem no inicio e no fim.
    O git faz essa mesma poda antes de rodar qualquer algoritmo.
    """
    prefixo = 0
    while alo + prefixo < ahi and blo + prefixo < bhi and a[alo + prefixo] == b[blo + prefixo]:
        prefixo += 1
    sufixo = 0
    while (
        ahi - sufixo - 1 >= alo + prefixo
        and bhi - sufixo - 1 >= blo + prefixo
        and a[ahi - sufixo - 1] == b[bhi - sufixo - 1]
    ):
        sufixo += 1
    return prefixo, sufixo


def validar(a: list[str], b: list[str], ops) -> bool:
    """Confere que o diff e coerente: refaz os dois arquivos a partir das operacoes."""
    antigo = [linha for tag, linha in ops if tag in (IGUAL, REMOVE)]
    novo = [linha for tag, linha in ops if tag in (IGUAL, INSERE)]
    return antigo == a and novo == b


def contar(ops) -> dict:
    iguais = sum(1 for t, _ in ops if t == IGUAL)
    removidas = sum(1 for t, _ in ops if t == REMOVE)
    inseridas = sum(1 for t, _ in ops if t == INSERE)
    return {"iguais": iguais, "removidas": removidas, "inseridas": inseridas}


# --------------------------------------------------------------------------
# Metricas de legibilidade
# --------------------------------------------------------------------------

TRIVIAIS = {"", "{", "}", "};", "})", "});", "(", ")", "[", "]", "end", "else", "fi", "done", "*/", "/*", "#", "//"}


def linha_trivial(linha: str) -> bool:
    """Linha de pouca informacao: vazia, so chave, 'end' etc.

    E justamente esse tipo de linha que confunde o diff baseado so em
    alinhamento: ela aparece muitas vezes e "casa" com o bloco errado.
    """
    s = linha.strip()
    return s in TRIVIAIS or (len(s) <= 2 and not any(c.isalnum() for c in s))


def blocos(ops):
    """Agrupa as operacoes em trechos maximos de mesma natureza (igual x mudanca)."""
    grupos = []
    for tag, linha in ops:
        tipo = "igual" if tag == IGUAL else "mudanca"
        if grupos and grupos[-1][0] == tipo:
            grupos[-1][1].append((tag, linha))
        else:
            grupos.append((tipo, [(tag, linha)]))
    return grupos


def metricas(ops, contexto: int = 3) -> dict:
    """Numeros usados para comparar a legibilidade de dois diffs.

    - blocos_de_mudanca: quantos trechos separados de mudanca existem.
      Menos blocos = mudanca mais coesa, mais facil de ler.
    - hunks: quantos '@@ ... @@' o diff unificado mostra (com 3 linhas de contexto).
    - casamentos_espurios: trechos de linhas iguais, formados SO por linhas
      triviais ('}', linha vazia...), presos entre duas mudancas. E o sintoma
      classico do diff que "embaralha" as chaves de funcoes diferentes.
    """
    grupos = blocos(ops)
    mudancas = [g for g in grupos if g[0] == "mudanca"]
    espurios = 0
    for k in range(1, len(grupos) - 1):
        tipo, itens = grupos[k]
        if tipo == "igual" and all(linha_trivial(l) for _, l in itens):
            espurios += 1
    return {
        **contar(ops),
        "blocos_de_mudanca": len(mudancas),
        "hunks": len(hunks(ops, contexto)),
        "casamentos_espurios": espurios,
    }


# --------------------------------------------------------------------------
# Formato unificado (o mesmo do `git diff`)
# --------------------------------------------------------------------------


@dataclass
class Hunk:
    inicio_a: int  # linha inicial no antigo (1-based)
    tam_a: int
    inicio_b: int
    tam_b: int
    linhas: list  # lista de (tag, texto, num_a, num_b)

    def cabecalho(self) -> str:
        def faixa(inicio, tam):
            if tam == 0:
                return f"{inicio - 1 if inicio > 0 else 0},0"
            return f"{inicio}" if tam == 1 else f"{inicio},{tam}"

        return f"@@ -{faixa(self.inicio_a, self.tam_a)} +{faixa(self.inicio_b, self.tam_b)} @@"

    def para_dict(self):
        d = asdict(self)
        d["cabecalho"] = self.cabecalho()
        return d


def numerar(ops):
    """Acrescenta o numero da linha no antigo e no novo a cada operacao."""
    na = nb = 0
    saida = []
    for tag, linha in ops:
        if tag == IGUAL:
            na += 1
            nb += 1
            saida.append((tag, linha, na, nb))
        elif tag == REMOVE:
            na += 1
            saida.append((tag, linha, na, None))
        else:
            nb += 1
            saida.append((tag, linha, None, nb))
    return saida


def hunks(ops, contexto: int = 3) -> list[Hunk]:
    """Corta o diff em hunks, mantendo `contexto` linhas iguais em volta de cada mudanca."""
    numeradas = numerar(ops)
    n = len(numeradas)
    mudancas = [i for i, item in enumerate(numeradas) if item[0] != IGUAL]
    if not mudancas:
        return []

    faixas = []
    ini, fim = max(0, mudancas[0] - contexto), min(n, mudancas[0] + contexto + 1)
    for i in mudancas[1:]:
        a, b = max(0, i - contexto), min(n, i + contexto + 1)
        if a <= fim:
            fim = max(fim, b)
        else:
            faixas.append((ini, fim))
            ini, fim = a, b
    faixas.append((ini, fim))

    resultado = []
    for ini, fim in faixas:
        trecho = numeradas[ini:fim]
        # numero da primeira linha do antigo/novo dentro do trecho
        na = nb = None
        consumidas_a = consumidas_b = 0
        for tag, _, x, y in numeradas[:ini]:
            if tag != INSERE:
                consumidas_a += 1
            if tag != REMOVE:
                consumidas_b += 1
        na, nb = consumidas_a + 1, consumidas_b + 1
        tam_a = sum(1 for t, *_ in trecho if t != INSERE)
        tam_b = sum(1 for t, *_ in trecho if t != REMOVE)
        resultado.append(Hunk(na, tam_a, nb, tam_b, trecho))
    return resultado


def unificado(ops, contexto: int = 3, nome_a: str = "a", nome_b: str = "b") -> str:
    """Texto no formato do `git diff` (diff unificado)."""
    partes = [f"--- {nome_a}", f"+++ {nome_b}"]
    for h in hunks(ops, contexto):
        partes.append(h.cabecalho())
        for tag, linha, _, _ in h.linhas:
            partes.append((" " if tag == IGUAL else tag) + linha)
    return "\n".join(partes) + "\n"
