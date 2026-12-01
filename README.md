# Analisadores de um subconjunto de C

Equipe: Pedro Belchior, Leonardo Sales e Antonio Neto.

Projeto em Python da disciplina de Autômatos e Compiladores. Implementa scanner
manual, parser LL(1) com pilha explícita e parser SLR(1) com coleção canônica
de itens LR(0). As tabelas e os conjuntos FIRST/FOLLOW são calculados pelo
próprio código, sem bibliotecas de geração de analisadores.

## Executar

Requisito: Python 3.10 ou superior. Não há pacotes para instalar com pip.
O projeto foi validado com Python 3.12 e 3.13 no Windows.

1. Extraia o ZIP inteiro.
2. Abra o terminal dentro da pasta `MiniC_Analisadores`.
3. Execute:

```console
python main.py
```

No Windows, se a instalação disponibilizar o Python Launcher, também pode usar
`py main.py`. No Linux/macOS, o comando pode ser `python3 main.py`.
Instalador oficial do Python: https://www.python.org/downloads/

O menu já abre com `exemplos/01_demonstracao.c` carregado.
Use 4 para ver os tokens, 5 para LL(1), 6 para SLR(1), 7 para comparar os dois,
8 para consultar estruturas e 9 para exportar os relatórios.
Na opção 2, termine o código digitado com uma linha contendo apenas `FIM`.

## Executar diretamente sem menu

```console
python main.py exemplos/01_demonstracao.c
python main.py exemplos/01_demonstracao.c --metodo lexico
python main.py exemplos/03_expressoes.c --metodo ll1 --passos
python main.py exemplos/03_expressoes.c --metodo slr --passos
python main.py exemplos/01_demonstracao.c --exportar relatorios
python main.py --exportar relatorios
python -m unittest discover -s testes -v
```

Código de saída da CLI: 0 = análise aceita; 1 = erro léxico/sintático;
2 = falha de arquivo/argumentos. A concordância entre os parsers também pode
ser SIM quando ambos rejeitam o programa: ela informa igualdade do resultado.

## Linguagem reconhecida

```c
int main() {
    int quantidade = 3;
    float preco = 12.5f;
    double total;
    total = quantidade * preco + 5.0;
    if (total >= 40.0 && quantidade != 0) {
        total = total - 2.0;
    } else {
        total = total + 2.0;
    }
    while (quantidade > 0) {
        quantidade = quantidade - 1;
    }
    for (int i = 0; i < 3; i = i + 1) {
        total = total + i;
    }
    do {
        total = total / 2.0;
    } while (total > 1.0);
    return 0;
}
```

- Apenas uma função principal, com a forma `int main() { ... }`.
- Tipos `int`, `float` e `double`; uma variável por declaração.
- Inicialização opcional e atribuição simples `identificador = expressão;`.
- `if`, `if/else`, `while`, `do/while`, `for`, blocos aninhados e `return expressão;`.
- `for (inicio; condicao; passo)`: as três partes são opcionais; o início pode
  ser declaração ou atribuição e o passo é uma atribuição (`i = i + 1`).
- Chaves obrigatórias no corpo de `if`, `else`, `while`, `do/while` e `for`.
- `+ - * / %`, sinais unários `+ -`, `!`, `< <= > >=`, `== !=`, `&& ||`.
- Identificadores ASCII, números decimais e comentários `//` e `/* ... */`.
- `main` é reservado neste subconjunto. Não é uma palavra reservada geral de C.

Não inclui pré-processador, strings, arrays, ponteiros, chamadas de função,
`++`, `--`, atribuição composta, `else if` sem bloco,
declaração múltipla, comando vazio `;` nem literais hexadecimais/octais. Esses recursos não fazem
parte da gramática selecionada; não é um reconhecedor de C completo.

O projeto verifica léxico e sintaxe. Não executa o programa, não gera código
e não valida tipos, declaração anterior ao uso, divisão por zero ou alcance
de variáveis. A lista de identificadores do scanner não é uma tabela semântica.

## Organização

| Arquivo | Responsabilidade |
| --- | --- |
| `main.py` | Menu, argumentos e integração |
| `minic/lexer.py` | Lexemas, classes e cadeia de tokens |
| `minic/grammar.py` | Duas gramáticas, produções, FIRST e FOLLOW |
| `minic/ll1.py` | Construção da tabela e pilha LL(1) |
| `minic/slr.py` | CLOSURE, GOTO, LR(0), tabelas e algoritmo SLR(1) |
| `minic/parsing.py` | Resultados, diagnóstico, histórico e conflito |
| `minic/reports.py` | Relatórios TXT e matrizes CSV |
| `exemplos/` | Dez programas para demonstração (09 mostra `for` e `do/while`) |
| `testes/test_projeto.py` | Testes funcionais e de integração |
| `docs/TRANSFORMACOES.md` | Preparação da gramática na ordem do enunciado |
| `docs/Guia_de_Estudos_MiniC.pdf` | Guia para estudar e apresentar |
| `docs/Guia_de_Estudos_MiniC.md` | Versão textual editável do guia |
| `relatorios_exemplo/` | Estruturas e rastros calculados para o exemplo 01 |

As produções LL(1) são numeradas de p1 em diante. No SLR, p0 é a produção
aumentada e p1 em diante correspondem às produções da gramática original.
Os números são próprios de cada gramática: p10 de uma não corresponde
necessariamente a p10 da outra.

## Entrega

O ZIP contém o código-fonte e os materiais de estudo. Repositório público:
https://github.com/Belchior-Almeida/MiniC_Analisadores Não é necessário publicar os caches Python ou relatórios
gerados novamente na pasta `relatorios/`.

O roteiro de até 15 minutos, a divisão sugerida entre os três integrantes e
as perguntas para revisão estão no guia. Não há conversor automático de
gramática ambígua: a preparação é documentada; o conversor é exigido pelo
enunciado apenas para equipes de cinco a seis pessoas.
