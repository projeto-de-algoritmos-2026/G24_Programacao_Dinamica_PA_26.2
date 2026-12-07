# Patience Diff — Comparação de Arquivos com Programação Dinâmica

## Vídeo de demonstração

[Assista ao vídeo de demonstração no YouTube](https://youtu.be/FsdRX-hPVC8?is=Zr6qW63q_mQNfWEe)

### Capturas de tela

**Comparação dos diffs**

![Comparação lado a lado entre o alinhamento por LCS e o Patience Diff](docs/imagens/comparacao-diffs.png)

**Matriz interativa da LCS**

![Matriz da LCS com o caminho usado para reconstruir o diff](docs/imagens/matriz-lcs.png)

**Pilhas da LIS e seleção de âncoras**

![Demonstração do método da paciência com cartas distribuídas em pilhas](docs/imagens/pilhas-lis.png)

---

## Problema real

Sistemas de controle de versão precisam identificar o que mudou entre duas versões de um arquivo. Entretanto, um diff com o menor número de inserções e remoções nem sempre é o mais fácil de interpretar: linhas repetidas, como chaves e linhas em branco, podem ocultar a estrutura das mudanças.
O projeto compara o alinhamento de sequências baseado na maior subsequência comum (LCS) com o Patience Diff, que usa linhas únicas como âncoras. A aplicação permite observar as diferenças, acompanhar os algoritmos e avaliar desempenho e legibilidade.

## Modelagem

Cada arquivo é representado por uma sequência de linhas. O resultado é uma sequência de operações: igualdade, remoção e inserção. O módulo [modelo.py](patience_diff/modelo.py) define esse formato, valida a reconstrução do arquivo e calcula métricas como blocos de mudança e casamentos espúrios (definidos por uma heurística).

## Alinhamento de sequências (LCS)

Implementado em [alinhamento.py](patience_diff/alinhamento.py), utiliza programação dinâmica para calcular a maior subsequência comum entre duas sequências A e B.
A tabela L[i][j] guarda o comprimento da LCS dos sufixos iniciados em i e j. As últimas linha e coluna são inicializadas com zero.
- Se A[i] = B[j], então L[i][j] = 1 + L[i+1][j+1].
- Caso contrário, L[i][j] = max(L[i+1][j], L[i][j+1]).
A reconstrução percorre a tabela e escolhe as operações de igualdade, remoção e inserção. Para sequências de comprimentos n e m, o número mínimo de inserções e remoções é n + m − 2L[0][0].

**Complexidade:** O(n·m) de tempo e espaço para a matriz.

## Maior subsequência crescente (LIS)

O módulo [lis.py](patience_diff/lis.py) implementa duas estratégias:
- **Programação dinâmica:** cada posição i guarda o tamanho da maior subsequência crescente que termina nela; D[i] = 1 + max(D[j]) para j < i e valor[j] < valor[i], ou 1 quando não há predecessor. Tempo O(n²) e espaço O(n). É usada como referência nos testes.
- **Método da paciência:** distribui os valores em pilhas usando busca binária e recupera a subsequência por ponteiros de predecessores. Tempo O(n log n) e espaço O(n). É a versão usada pelo Patience Diff.

## Patience Diff

Implementado em [patience.py](patience_diff/patience.py). Identifica linhas presentes uma única vez em ambos os arquivos, ordena os pares pela posição no primeiro arquivo e usa a LIS das posições no segundo para selecionar âncoras que respeitam a ordem.
O algoritmo resolve recursivamente as lacunas entre âncoras, preserva extremos comuns e utiliza o alinhamento por LCS quando não encontra âncoras. A seleção por LIS custa O(k log k) para k pares candidatos; esse custo não representa o algoritmo completo, que no pior caso pode recorrer à matriz quadrática.

## Visualização e cenários de demonstração

| Recurso | O que demonstra |
| --- | --- |
| Troca de função (JavaScript) | Diferenças na organização dos blocos de mudança |
| Função movida (Python) e texto livre | Comparação de exemplos e entradas personalizadas |
| Matriz LCS | Preenchimento, recorrência e reconstrução passo a passo |
| Pilhas da LIS | Seleção das âncoras e recuperação da subsequência |
| Desempenho e mundo real | Tempo, memória, legibilidade e comparação com o Git |

## Como executar

**Pré-requisitos:** Python 3.9+; Git para análise de repositórios e testes de integração. Não é necessário instalar bibliotecas externas. No Windows, substitua python3 por python, se necessário.

```bash
python3 servidor.py --abrir
```
Acesse [http://127.0.0.1:8642](http://127.0.0.1:8642).

## Como executar testes

```bash
python3 -m unittest -v
```
Os 13 testes verificam a LIS otimizada contra a versão quadrática, a LCS contra uma implementação independente, a validade dos diffs, a recorrência da matriz, casos de borda e a comparação com o Git.

## Experimentos

Os resultados salvos em resultados/ incluem o benchmark de desempenho e a análise de 300 commits do Homebrew. A interface permite consultá-los sem repetir os experimentos. Para gerar novos resultados:
```bash
python3 -m patience_diff.benchmark --modo completo
python3 -m patience_diff.repositorio /caminho/do/repositorio --commits 300 --saida resultados/repositorio.json
```
O tempo e a memória dependem da máquina; a análise histórica depende da revisão do repositório. O Patience Diff favorece a legibilidade, mas não garante um diff mínimo.

## Estrutura do projeto

- [patience_diff/](patience_diff/): algoritmos, modelo, exemplos, experimentos e linha de comando.
- [servidor.py](servidor.py): API e servidor HTTP local.
- [web/](web/): HTML, CSS e JavaScript da demonstração.
- [tests/](tests/): testes automatizados.
- [resultados/](resultados/): dados experimentais gerados.

---

## Colaboradores

| [Camila Cavalcante](https://github.com/CamilaSilvaC) | [Luísa Ferreira](https://github.com/luisa12ll) |
| :---: | :---: |
| <img src="https://github.com/CamilaSilvaC.png" alt="Camila" width="120"> | <img src="https://github.com/luisa12ll.png" alt="Luísa" width="120"> |
