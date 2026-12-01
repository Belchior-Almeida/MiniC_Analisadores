# Validação da entrega

Ambiente de execução: Windows, Python 3.12 e 3.13.

Comando executado na raiz do projeto:

```console
python -m unittest discover -s testes -v
```

Resultado: 33 testes aprovados. Os testes incluem múltiplas entradas por
método; 33 é a quantidade de métodos da suíte, não o total de programas analisados.

- Scanner: categorias, posições, números, comentários e maior operador.
- Erros lexicais: candidatos numéricos inteiros inválidos, caracteres,
  palavras reservadas e operadores fora do subconjunto.
- FIRST/FOLLOW: cadeias anuláveis e propagação entre não terminais.
- LL(1): conflitos FIRST/FIRST e FIRST/FOLLOW, epsilon e MATCH.
- SLR(1): conflitos shift/reduce e reduce/reduce; CLOSURE/GOTO conhecido
  com sete estados; redução vazia; precedência e associação à esquerda.
- Integração: dez arquivos (incluindo `for` e `do/while`), entradas válidas e inválidas, posições de erro,
  250 expressões geradas com semente fixa e concordância após remover
  cada token do exemplo de demonstração.
- Escala: programa com 1.200 atribuições, sem depender da pilha recursiva Python.
- CLI: retorno de sucesso, erro léxico, erro sintático, arquivo inexistente
  e navegação no menu com histórico das duas análises.
- Exportação: matrizes CSV retangulares, passos e atualização de relatórios
  após erro léxico, sem deixar um rastro antigo de aceitação.

## Estruturas calculadas

| Estrutura | Quantidade |
| --- | --- |
| Produções LL(1) | 64 |
| Células LL(1) preenchidas | 173 |
| Produções SLR(1) originais | 58 |
| Produções SLR(1) com a aumentada | 59 |
| Estados LR(0) | 111 |
| Células ACTION preenchidas | 736 |
| Células GOTO preenchidas | 153 |
| Conflitos nas gramáticas entregues | 0 |

Os relatórios de `relatorios_exemplo/` foram gerados com:

```console
python main.py exemplos/01_demonstracao.c --exportar relatorios_exemplo
```

O exemplo foi aceito pelos dois métodos. As quantidades podem ser
reproduzidas por `resumo.txt`, pelas matrizes e pelas listas de itens.

Esta validação é funcional e estrutural. Não afirma implementar análise
semântica, execução de programas, C completo ou reconhecimento de todas
as possíveis entradas por enumeração de testes.
