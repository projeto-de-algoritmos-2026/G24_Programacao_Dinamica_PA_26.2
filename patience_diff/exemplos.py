"""Exemplos prontos para a demonstracao (aba "Comparar" da pagina)."""

FRETE_ANTIGO = """\
import { carregarPedido } from "./pedidos";

// Calcula o frete de um pedido
function calcularFrete(pedido)
{
    let total = 0;
    for (const item of pedido.itens)
    {
        console.log("Item: " + item.nome);
        total += item.peso * 2;
    }
}

function fatorial(n)
{
    if (n > 1)
    {
        return fatorial(n - 1) * n;
    }
    return 1;
}

function main()
{
    calcularFrete(fatorial(10));
}
"""

FRETE_NOVO = """\
import { carregarPedido } from "./pedidos";

function fibonacci(n)
{
    if (n > 2)
    {
        return fibonacci(n - 1) + fibonacci(n - 2);
    }
    return 1;
}

// Calcula o frete de um pedido
function calcularFrete(pedido)
{
    let total = 0;
    for (const item of pedido.itens)
    {
        total += item.peso * 2;
    }
}

function main()
{
    calcularFrete(fibonacci(10));
}
"""

MOVER_ANTIGO = """\
def somar(itens):
    total = 0
    for x in itens:
        total += x
    return total

def media(itens):
    if not itens:
        return 0
    return somar(itens) / len(itens)

def maior(itens):
    resposta = itens[0]
    for x in itens:
        if x > resposta:
            resposta = x
    return resposta
"""

MOVER_NOVO = """\
def maior(itens):
    resposta = itens[0]
    for x in itens:
        if x > resposta:
            resposta = x
    return resposta

def somar(itens):
    total = 0
    for x in itens:
        total += x
    return total

def media(itens):
    if not itens:
        return 0
    return somar(itens) / len(itens)
"""

EXEMPLOS = [
    {
        "id": "frete",
        "nome": "Troca de função: o caso clássico (JavaScript)",
        "descricao": "A função 'fatorial' sai, 'fibonacci' entra no topo e 'calcularFrete' "
        "perde uma linha. Os dois diffs têm o MESMO tamanho, mas o alinhamento casa as "
        "chaves de funções diferentes e picota a mudança em vários blocos.",
        "antigo": FRETE_ANTIGO,
        "novo": FRETE_NOVO,
    },
    {
        "id": "mover",
        "nome": "Função movida de lugar (Python), caso de controle",
        "descricao": "A função 'maior' sai do fim e vai para o começo. Aqui os dois "
        "algoritmos dão o mesmo resultado: nem sempre o patience muda alguma coisa.",
        "antigo": MOVER_ANTIGO,
        "novo": MOVER_NOVO,
    },
]
