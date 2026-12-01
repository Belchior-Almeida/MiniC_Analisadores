# Guia de estudos dos analisadores de C

Equipe: Pedro Belchior, Leonardo Sales e Antonio Neto

Este guia explica como estudar, executar e apresentar o scanner e os analisadores LL(1) e SLR(1) do projeto. O programa recebe código de um subconjunto de C, produz tokens e verifica sua estrutura por dois métodos. Ele reconhece a sintaxe; não executa instruções nem calcula o resultado das expressões.

O objetivo da equipe é conseguir acompanhar uma entrada desde seus caracteres até a aceitação ou a indicação de erro, explicar de onde vêm as tabelas e localizar cada algoritmo no código.

## Percurso de estudo

| Parte | Assunto | Página |
| --- | --- | --- |
| 1 | Execução e menu | 2 |
| 2 | Linguagem escolhida | 3 |
| 3 | Scanner e tokens | 4 |
| 4 | Expressões regulares e decisões léxicas | 5 |
| 5 | Preparação da gramática | 6 |
| 6 | Recursão e fatoração | 7 |
| 7 | FIRST e FOLLOW | 8 |
| 8 | Tabela LL1 | 9 |
| 9 | Pilha e MATCH | 10 |
| 10 | Itens LR0 e estados | 11 |
| 11 | Tabela e algoritmo SLR1 | 12 |
| 12 | Integração e erros | 13 |
| 13 | Código e validação | 14 |
| 14 | Apresentação em equipe | 15 |
| 15 | Revisão e leituras | 16 |

Comece pelo exemplo de demonstração, depois observe os tokens, as produções utilizadas e os passos de cada pilha. As tabelas completas e os rastros já calculados estão em `relatorios_exemplo/`; também podem ser gerados novamente pelo menu.

<!-- PAGE -->

## 1 Execução e menu

Extraia o ZIP inteiro e abra o terminal dentro da pasta `MiniC_Analisadores`. É necessário ter Python 3.10 ou superior. O código não depende de instalação de pacotes com pip. A validação desta entrega foi feita com Python 3.12 e 3.13 no Windows.

```console
python main.py
```

No Windows, `py main.py` também funciona quando o Python Launcher está instalado. No Linux ou macOS, o executável pode se chamar `python3`. Se o comando abrir a Microsoft Store ou não for encontrado, instale o Python pelo site oficial indicado no README.

O menu começa com `01_demonstracao.c` carregado. A opção 1 carrega outro arquivo; a opção 2 aceita código digitado, encerrado com uma linha contendo somente `FIM`. A opção 3 mostra a entrada atual.

| Opção | Resultado |
| --- | --- |
| 4 | Lexemas, classes, posições e cadeia de tokens |
| 5 | Análise LL(1), com passos opcionais |
| 6 | Análise SLR(1), com passos opcionais |
| 7 | Execução dos dois métodos e comparação |
| 8 | Gramáticas, conjuntos, itens e tabelas |
| 9 | Exportação de relatórios TXT e matrizes CSV |
| 10 | Caminhos dos dez exemplos |

Também é possível executar diretamente, sem usar o menu:

```console
python main.py exemplos/01_demonstracao.c
python main.py exemplos/03_expressoes.c --metodo ll1 --passos
python main.py exemplos/03_expressoes.c --metodo slr --passos
python main.py exemplos/01_demonstracao.c --exportar relatorios
python -m unittest discover -s testes -v
```

Para observar somente o scanner, use `--metodo lexico`. A CLI retorna 0 se a análise escolhida aceita, 1 se há erro léxico ou sintático e 2 em falhas de arquivo ou argumentos. O menu permanece aberto após erros de entrada para permitir novas tentativas.

<!-- PAGE -->

## 2 Linguagem escolhida

Python é a linguagem da implementação. A linguagem de entrada é um subconjunto de C. O nome MiniC identifica este projeto didático e não significa que todo programa em C será reconhecido.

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
    return 0;
}
```

Cada programa tem uma única função principal na forma `int main()`. Dentro dela há declarações, atribuições, condicionais, repetições `while`, `do/while` e `for`, blocos e `return expressão;`. A inicialização é opcional e cada declaração contém uma variável.

As chaves dos corpos de `if`, `else`, `while`, `do/while` e `for` são obrigatórias. No `for (inicio; condicao; passo)`, as três partes são opcionais; o passo é uma atribuição como `i = i + 1`. Para encadear condicionais, escreva outro `if` dentro do bloco de `else`. A forma direta `else if` foi deixada fora do subconjunto.

| Grupo | Recursos |
| --- | --- |
| Tipos | int, float, double |
| Aritmética | +, -, *, /, % e parênteses |
| Comparações | <, <=, >, >=, ==, != |
| Lógica | &&, \|\| e ! |
| Unários | + e - antes de um operando |

Não há pré-processador, strings, arrays, ponteiros, outras funções, chamadas, `++` ou atribuições como `+=`. Esses limites estão definidos no README e na gramática.

O scanner reconhece inteiros e reais. Quem restringe onde esses tokens podem aparecer é o parser. A declaração de variáveis e a compatibilidade dos tipos não são verificadas semanticamente. Por exemplo, `%` com um real pode passar pela sintaxe e continuaria inadequado segundo as regras de tipos de C.

<!-- PAGE -->

## 3 Scanner e tokens

O scanner é a primeira etapa. Ele percorre o texto, ignora espaços e comentários e identifica unidades relevantes. Sua implementação está na função `scan`, em `minic/lexer.py`.

Considere a entrada:

```c
int idade = 21;
```

| Lexema | Classe | Terminal da gramática |
| --- | --- | --- |
| int | PALAVRA_RESERVADA | int |
| idade | IDENTIFICADOR | id |
| = | OPERADOR | = |
| 21 | NUMERO_INTEIRO | num_int |
| ; | DELIMITADOR | ; |

Lexema é o trecho efetivamente escrito, como `idade`. Classe é a categoria do trecho, como IDENTIFICADOR. Token é o registro entregue ao parser; contém terminal, lexema, linha, coluna e classe. O terminal simplifica a decisão sintática: tanto `idade` quanto `total` chegam à gramática como `id`.

A cadeia desse fragmento é:

```text
int id = num_int ; $
```

O scanner acrescenta `$` para representar o fim da entrada. Ele não precisa aparecer no código C e não é o ponto e vírgula. O parser só aceita quando reconhece o programa completo e encontra esse marcador no momento correto.

Esse fragmento isolado tem tokens válidos, mas não é um programa completo da gramática: falta o bloco `int main()`. Isso demonstra por que uma cadeia lexicalmente válida ainda pode ser rejeitada pelo parser.

O scanner também apresenta os identificadores encontrados. Essa lista é um inventário lexical, não uma tabela semântica com tipos e escopos. A função `advance` atualiza linha e coluna; `emit` registra o token e avança o cursor. Comentários não geram tokens, mas suas quebras de linha continuam sendo contadas.

<!-- PAGE -->

## 4 Expressões regulares e decisões léxicas

A expressão regular dos identificadores é:

```text
[A-Za-z_][A-Za-z0-9_]*
```

O primeiro caractere deve ser letra ASCII ou sublinhado. Depois podem aparecer letras, números e sublinhado. O asterisco permite zero ou mais repetições: `x`, `_valor` e `valor2` são válidos. Nomes com acentos ficam fora deste subconjunto.

No scanner, essa expressão é aplicada diretamente: `IDENTIFIER_RE.match(source, pos)` em `lexer.py` consome o maior trecho que casa com ela, e o resultado é classificado como palavra reservada ou identificador. Para validar números, usa `re.fullmatch`, da biblioteca padrão, após reunir o candidato inteiro.

```text
Inteiro: (?:0|[1-9][0-9]*)

Real:
(?:(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?
|[0-9]+[eE][+-]?[0-9]+)[fF]?
```

A regex real acima foi dividida em duas linhas para leitura; no código é uma única expressão sem a quebra. Ela aceita exemplos como `12.5`, `.5`, `2.`, `1e3`, `1.2e-3` e `12.5f`. O sufixo `f` ou `F` só aparece em literais reais.

| Entrada | Tratamento |
| --- | --- |
| -12 | Operador - seguido de num_int |
| 1e-3 | Um único num_real |
| 12abc | Erro no literal completo |
| 1e+ | Erro por expoente incompleto |
| 01 e 0x10 | Literais octais e hexadecimais não suportados |
| >= e && | Um token por operador composto |

Para `12abc`, o scanner não separa silenciosamente `12` e `abc`: consome o candidato completo e rejeita sua forma. Essa decisão fornece um diagnóstico mais direto.

Os comentários são reconhecidos antes de interpretar `/` como divisão. Operadores de dois caracteres são verificados antes dos de um caractere. Operadores não suportados como `++` são rejeitados, evitando interpretá-los como dois sinais `+`. Palavras reservadas são comparadas com o identificador completo: `ifx` continua sendo um identificador.

<!-- PAGE -->

## 5 Preparação da gramática

Uma gramática livre de contexto possui não terminais, terminais, produções e símbolo inicial. Neste projeto, `Programa` é o inicial; `Bloco` e `Expr` são não terminais; `int`, `id` e `;` são terminais. Uma produção descreve como substituir um não terminal.

```text
Programa -> int main ( ) Bloco
Bloco -> { Lista }
```

O símbolo `ε` representa a cadeia vazia. No código Python, uma produção vazia usa a tupla `()`: epsilon não vira token nem é empilhado como um caractere.

O enunciado determina a sequência: eliminar ambiguidades, incluir associatividade e precedência, retirar recursão à esquerda e fatorar. A preparação específica está documentada em `docs/TRANSFORMACOES.md`.

### a Eliminar ambiguidades

Sem chaves, `if (a) if (b) x=1; else x=2;` permite duas associações do `else` numa gramática ingênua. O subconjunto exige blocos e, assim, delimita cada corpo. Essa escolha restringe a linguagem aceita; não pretende preservar todas as formas de C.

Uma regra genérica `Expr -> Expr op Expr` também permite mais de uma árvore. A equipe precisa escolher uma interpretação única para os operadores. Essa decisão de desambiguação é codificada pelos níveis da próxima etapa.

### b Incluir precedência e associatividade

| Menor para maior precedência | Associação |
| --- | --- |
| Ou com \|\| | Esquerda |
| E com && | Esquerda |
| Igualdade com == e != | Esquerda |
| Relação com <, <=, > e >= | Esquerda |
| Soma com + e - | Esquerda |
| Produto com *, / e % | Esquerda |
| Unários com !, + e - | Direita |

`2+3*4` agrupa como `2+(3*4)`. `8-3-1` agrupa como `(8-3)-1`. Parênteses permitem escolher outro agrupamento. O projeto reconhece essas estruturas e não calcula 14 ou 4 durante a análise.

<!-- PAGE -->

## 6 Recursão e fatoração

### c Eliminar a recursão à esquerda para LL1

Uma regra como `Soma -> Soma + Produto` começa novamente por `Soma`. Isso dificulta a escolha preditiva de um parser descendente. A versão LL(1) usa uma cauda:

```text
Antes:
Soma -> Soma + Produto | Soma - Produto | Produto

Depois:
Soma -> Produto SomaResto
SomaResto -> + Produto SomaResto
           | - Produto SomaResto
           | ε
```

Esse procedimento é aplicado aos seis níveis de operadores binários. A lista de comandos muda de `Lista -> Lista Comando | ε` para `Lista -> Comando Lista | ε`. Unários prefixos já consomem um terminal antes de recorrer novamente.

A cauda à direita muda a forma da árvore concreta. Em um futuro avaliador, a sequência `8-3-1` deve ser acumulada da esquerda para a direita. Usar caudas não autoriza calcular `8-(3-1)`. O projeto atual não constrói AST nem avalia expressões; a gramática SLR registra a associação à esquerda diretamente.

### d Fatorar os prefixos comuns

```text
Antes:
Condicional -> if ( Expr ) Bloco
             | if ( Expr ) Bloco else Bloco

Depois:
Condicional -> if ( Expr ) Bloco Senao
Senao -> else Bloco | ε
```

O prefixo comum é reconhecido uma vez. Depois dele, `else` escolhe a primeira alternativa de `Senao`; um terminal de FOLLOW(Senao) permite a alternativa vazia.

A declaração recebe tratamento semelhante:

```text
Declaracao -> Tipo id Inicializacao
Inicializacao -> = Expr | ε
```

No `for`, as partes opcionais do cabeçalho viram não terminais com alternativa vazia, em vez de doze regras (3 × 2 × 2 combinações) com o prefixo `for (`:

```text
Repeticao -> for ( ParaInicio ; ParaCondicao ; ParaPasso ) Bloco
ParaInicio -> Declaracao | Atribuicao | ε
ParaCondicao -> Expr | ε
ParaPasso -> Atribuicao | ε
```

São usadas 64 produções LL(1). A gramática SLR tem 58 produções e conserva a recursão à esquerda dos níveis de expressão e da lista. As duas descrevem as mesmas sequências de tokens do subconjunto escolhido. A adequação de cada gramática ao seu método é verificada pela ausência de conflitos nas respectivas tabelas; a equivalência das linguagens decorre das transformações descritas, complementada pelos testes.

<!-- PAGE -->

## 7 FIRST e FOLLOW

FIRST de uma sequência informa quais terminais podem aparecer em seu início. Quando a sequência pode desaparecer, FIRST também contém `ε`. FOLLOW de um não terminal informa quais terminais podem aparecer imediatamente depois dele em uma derivação, incluindo `$` quando ele pode terminar o programa.

| Não terminal | FIRST | FOLLOW |
| --- | --- | --- |
| Programa | int | $ |
| Tipo | int, float, double | id |
| Inicializacao | =, ε | ; |
| Expr | !, (, +, -, id, num_int, num_real | ), ; |
| Lista | do, double, float, for, id, if, int, return, while, {, ε | } |

Para `Tipo -> int | float | double`, FIRST é obtido diretamente pelos terminais de cada alternativa. Para `Inicializacao -> = Expr | ε`, entram `=` e `ε`.

FOLLOW(Tipo) contém `id` porque existe `Declaracao -> Tipo id Inicializacao`. FOLLOW(Inicializacao) contém `;` porque a inicialização encerra a declaração e existe `Comando -> Declaracao ;`. Essa informação precisa ser propagada de uma produção para outra.

### Algoritmo de FIRST

Comece com conjuntos vazios. Para cada produção `A -> X1 X2 ...`, acrescente FIRST(X1) sem epsilon. Se X1 puder desaparecer, examine X2 e assim por diante. Se todos puderem desaparecer, acrescente epsilon a FIRST(A). Repita até não haver mudança.

### Algoritmo de FOLLOW

Coloque `$` no FOLLOW do símbolo inicial. Para cada ocorrência de `B` numa produção `A -> α B β`, acrescente FIRST(β) sem epsilon a FOLLOW(B). Se β puder desaparecer, acrescente FOLLOW(A) a FOLLOW(B). Repita até estabilizar. Epsilon nunca entra em FOLLOW.

As funções `_first_sets`, `_follow_sets` e `first_of` estão em `grammar.py`. O cálculo até estabilizar trata dependências indiretas e cadeias de símbolos anuláveis. O relatório do SLR utiliza a gramática aumentada; o do LL(1) utiliza sua gramática original.

<!-- PAGE -->

## 8 Tabela LL1

A tabela preditiva tem linhas para não terminais e colunas para terminais, incluindo `$`. A célula `M[A, a]` informa qual produção usar quando o topo da pilha é A e o próximo token é a.

Para cada produção `A -> α`, insira a produção nas colunas de FIRST(α), retirando epsilon. Se α puder desaparecer, insira também nas colunas de FOLLOW(A).

No projeto, as tabelas são dicionários Python com chaves `(nao_terminal, terminal)`. O relatório TXT mostra células preenchidas. O CSV mostra a matriz completa; uma célula vazia representa erro.

| Célula | Produção selecionada |
| --- | --- |
| M[Programa, int] | Programa -> int main ( ) Bloco |
| M[Tipo, float] | Tipo -> float |
| M[Inicializacao, =] | Inicializacao -> = Expr |
| M[Inicializacao, ;] | Inicializacao -> ε |
| M[SomaResto, +] | SomaResto -> + Produto SomaResto |
| M[SomaResto, ;] | SomaResto -> ε |

O exemplo da inicialização é particularmente útil. Depois de `int x`, se o token seguinte é `=`, ainda há expressão para reconhecer. Se é `;`, a inicialização desaparece e o comando pode terminar. A decisão usa somente o próximo token.

### Como reconhecer um conflito

Se duas produções diferentes forem inseridas na mesma célula, a gramática não pode ser usada dessa forma pelo parser LL(1). O construtor levanta `GrammarConflict`, em vez de escolher arbitrariamente uma delas.

Considere `S -> a | a b`. Ambas as alternativas começam com `a`. Sem fatoração, a célula M[S,a] teria duas produções. O teste automatizado verifica que esse caso é detectado. Outro teste cobre conflito envolvendo uma alternativa vazia e FOLLOW.

A tabela entregue possui 173 células preenchidas, sem conflitos. A numeração das produções é consultada na própria gramática LL(1); ela não deve ser confundida com a numeração do SLR.

<!-- PAGE -->

## 9 Pilha LL1 e MATCH

O parser LL(1) usa uma pilha explícita, iniciada com `$` e `Programa`. O topo fica à direita. O cursor de entrada aponta para o primeiro token produzido pelo scanner.

```text
Pilha inicial: $ Programa
Entrada: int main ( ) { return num_int ; } $
```

Se o topo é não terminal, consulte a tabela. Retire esse símbolo e empilhe o lado direito da produção em ordem inversa, para que o símbolo mais à esquerda seja processado primeiro. Uma produção vazia apenas retira o não terminal.

Se o topo é terminal, ele precisa ser igual ao próximo token. Nesse caso ocorre MATCH: retire o terminal da pilha e avance a entrada. Um MATCH não é uma redução SLR; é o casamento entre o terminal esperado e o token encontrado.

| Passo inicial | Pilha ou ação |
| --- | --- |
| 1 | $ Programa |
| 2 | Aplicar Programa -> int main ( ) Bloco |
| 3 | $ Bloco ) ( main int |
| 4 | MATCH int |
| 5 | MATCH main |
| 6 | MATCH ( |
| 7 | MATCH ) |
| 8 | Expandir Bloco -> { Lista } |

Após as expansões e os casamentos restantes, a aceitação acontece quando o topo é `$` e o token de entrada também é `$`. Se houver código extra depois do bloco principal, essa condição não será alcançada corretamente e o programa será rejeitado.

O histórico registra pilha antes da ação, entrada restante e ação aplicada. Na entrada restante, são mostrados até 16 tokens por linha; o arquivo continua registrando todos os passos. Esse recorte evita linhas de entrada excessivamente longas.

No código, acompanhe `LL1Parser.parse` em `ll1.py`. Observe `stack.extend(reversed(p.rhs))`, `stack.pop()` e `pos += 1`. Os testes verificam que cada token da entrada, exceto o marcador final, possui exatamente um MATCH em um programa aceito.

<!-- PAGE -->

## 10 Itens LR0 e coleção de estados

O SLR começa com a gramática aumentada:

```text
p0: Programa_aumentado -> Programa
```

Um item LR(0) é uma produção acompanhada de um ponto que indica quanto de seu lado direito já foi reconhecido. O ponto é uma marca do algoritmo, não um caractere da entrada.

```text
Programa -> · int main ( ) Bloco
Programa -> int · main ( ) Bloco
Programa -> int main ( ) Bloco ·
```

O primeiro item está esperando `int`. O segundo já reconheceu `int`. O terceiro está completo e pode permitir uma redução, dependendo da regra da tabela SLR.

### CLOSURE

Se o ponto está imediatamente antes de um não terminal B, inclua os itens de todas as produções de B com o ponto no início. Continue até não surgir item novo. Para uma produção vazia, o item já está completo.

### GOTO

Para calcular GOTO de um conjunto e um símbolo X, avance o ponto nos itens que estão esperando X e, depois, aplique CLOSURE ao conjunto obtido.

### Coleção canônica

O estado inicial é CLOSURE do item aumentado. A partir dele, calcule GOTO para os símbolos possíveis. Cada conjunto novo de itens vira um estado. Repita até explorar todos os estados. O código ordena os símbolos para obter numeração reproduzível.

Neste projeto, o estado inicial contém:

```text
I0
  Programa_aumentado -> · Programa
  Programa -> · int main ( ) Bloco

GOTO(I0, Programa) = I1
GOTO(I0, int) = I2
```

O estado I1 contém o item aumentado completo e aceita apenas diante de `$`. O projeto gera 111 estados LR(0). Consulte todos os itens e transições em `itens_lr0.txt`. Em `slr.py`, os métodos correspondentes são `closure`, `goto` e `_canonical_collection`.

<!-- PAGE -->

## 11 Tabela e algoritmo SLR1

SLR utiliza estados e um token de lookahead. ACTION relaciona estado e terminal com uma ação. GOTO relaciona estado e não terminal com o próximo estado após uma redução.

| Registro | Significado |
| --- | --- |
| sN | SHIFT para o estado N |
| rN | REDUCE pela produção pN |
| acc | Aceitar o programa |
| Célula vazia | Erro sintático |

### Construção das tabelas

Uma transição LR(0) por terminal gera SHIFT em ACTION. Uma transição por não terminal gera uma entrada de GOTO. Para um item completo `A -> α ·`, insira a redução somente nas colunas pertencentes a FOLLOW(A). O item aumentado completo gera `acc` diante de `$`.

Essa restrição por FOLLOW diferencia a construção SLR da regra irrestrita de redução LR(0). Um item completo não significa que se deve reduzir diante de qualquer token.

Por exemplo, ACTION[I0,int] contém s2 e GOTO[I0,Programa] contém 1. ACTION[I1,$] contém acc. As demais entradas são calculadas da mesma maneira a partir dos itens e dos conjuntos.

### Execução

A pilha de estados começa em `[0]`; a pilha de símbolos começa vazia. A cada passo, o parser consulta ACTION com o estado do topo e o próximo token.

SHIFT empilha o terminal e o novo estado e avança a entrada. REDUCE por `A -> α` remove tantos símbolos e estados quantos forem os símbolos de α, consulta GOTO com o estado que ficou no topo e A, e empilha A e o destino. A redução não avança a entrada. Para epsilon, remove zero símbolos e zero estados.

O código mantém as pilhas separadas, mas o relatório as intercala para facilitar a leitura: `0 int 2 main 3 ...`. Quando aparece `acc`, a análise termina com aceitação.

Existem 736 células ACTION e 153 células GOTO preenchidas, sem conflitos. Conflitos shift/reduce e reduce/reduce são erros explícitos de construção, cobertos por testes. O parser não usa precedência externa para ocultar um conflito.

<!-- PAGE -->

## 12 Integração e tratamento de erros

O caminho da entrada é: leitura do arquivo, scanner, cadeia de tokens e execução do método sintático escolhido. Na comparação entre LL(1) e SLR(1), os dois recebem a mesma cadeia; somente as gramáticas e os algoritmos diferem.

| Arquivo de exemplo | Resultado esperado |
| --- | --- |
| 01_demonstracao.c | Aceito pelos dois |
| 02_condicionais_aninhadas.c | Aceito pelos dois |
| 03_expressoes.c | Aceito pelos dois |
| 04_erro_lexico.c | Scanner rejeita 12abc |
| 05_erro_ponto_virgula.c | Ambos rejeitam a sintaxe |
| 06_erro_condicional.c | Ambos rejeitam a falta de chave |
| 07_erro_operador.c | Scanner rejeita ++ |
| 08_limite_semantico.c | Ambos aceitam a sintaxe |
| 09_lacos.c | Aceito pelos dois (for e do/while) |
| 10_erro_do_while.c | Ambos rejeitam a falta de ; após do/while |

Erro léxico ocorre quando o scanner encontra um candidato inválido ou um recurso lexical fora do subconjunto, como `12abc`, `@` ou comentário sem fechamento. Nessa situação os parsers não recebem uma cadeia completa e não são executados.

Erro sintático ocorre quando os tokens são conhecidos, mas sua organização não corresponde à gramática. Uma declaração sem ponto e vírgula é um exemplo. O diagnóstico mostra linha, coluna, token encontrado e os terminais esperados na situação atual. Os dois métodos podem detectar o problema com listas de esperados diferentes.

O programa interrompe a análise no primeiro erro. Não há recuperação automática para produzir uma lista completa de erros do arquivo.

### Por que o exemplo semântico é aceito

```c
int main() {
    fantasma = 10 / 0;
    return 0;
}
```

A atribuição tem a forma `id = Expr ;`, portanto é sintaticamente reconhecida. Descobrir que `fantasma` não foi declarada e avaliar divisão por zero exige outras etapas. O projeto não executa a expressão nem a classifica como semanticamente correta. Use esse exemplo para explicar com precisão o limite da implementação.

<!-- PAGE -->

## 13 Código e validação

| Módulo | Onde concentrar o estudo |
| --- | --- |
| lexer.py | Token, scan, advance, emit e regex de identificadores e números |
| grammar.py | Production, Grammar, FIRST, FOLLOW e regras |
| ll1.py | Construção de M e parse com pilha |
| slr.py | CLOSURE, GOTO, coleção, tabelas e parse |
| parsing.py | Resultado, histórico e diagnóstico |
| reports.py | Dados calculados convertidos em TXT/CSV |
| main.py | Leitura, menu e integração dos métodos |

Leia o código nessa ordem: scanner, gramáticas, FIRST/FOLLOW, LL(1), SLR(1) e integração. Nos métodos de análise, observe separadamente a criação das tabelas e seu uso para reconhecer a entrada.

As tabelas não estão preenchidas manualmente no código. Elas são produzidas a partir das regras declaradas. Os algoritmos sintáticos utilizam listas, conjuntos e dicionários do Python, além de recursos da biblioteca padrão. Não há PLY, ANTLR, Lark ou outro gerador de parser.

### Testes entregues

A suíte possui 33 métodos de teste e inclui vários casos em cada um. Foram verificados reconhecimento lexical, posições, operadores compostos, candidatos numéricos inválidos, FIRST/FOLLOW com epsilon, conflitos de tabela, CLOSURE/GOTO, aceitação, rejeição e integração do terminal.

Há 250 expressões geradas com semente fixa, comparação dos dois métodos ao remover cada token do exemplo principal e uma entrada com 1.200 atribuições. A remoção de um token nem sempre torna o programa inválido; o teste exige que os dois métodos concordem, sem presumir rejeição em todos os casos.

Outros testes verificam que a redução de multiplicação ocorre antes da soma e que a primeira subtração de `8-3-1` é reduzida antes de consumir a segunda. A suíte passou integralmente em Python 3.12 e 3.13. Testes finitos fornecem evidência e não demonstram, sozinhos, equivalência para qualquer entrada possível.

```console
python -m unittest discover -s testes -v
```

Se as regras forem modificadas, recalcule os relatórios e execute os testes. Alterações na gramática podem mudar os números das produções, os estados e o conteúdo das tabelas.

<!-- PAGE -->

## 14 Apresentação em equipe

O roteiro abaixo ocupa aproximadamente 14 minutos e deixa um minuto para transições. Os três integrantes devem conhecer o percurso completo, mesmo que cada um aprofunde uma parte.

| Tempo | Responsável | Conteúdo |
| --- | --- | --- |
| 0 a 1 min | Pedro Belchior | Objetivo e subconjunto de C |
| 1 a 4 min | Pedro Belchior | Scanner, regex, lexemas e tokens |
| 4 a 8 min | Leonardo Sales | Preparação, FIRST/FOLLOW, tabela e pilha LL(1) |
| 8 a 12 min | Antonio Neto | LR(0), ACTION/GOTO e análise SLR(1) |
| 12 a 14 min | Equipe | Entrada válida, erros e limites |

### Fala de abertura

Nosso projeto implementa em Python um scanner e dois analisadores sintáticos para um subconjunto de C. O scanner transforma os caracteres em tokens. Depois, LL(1) e SLR(1) verificam a mesma entrada com estratégias diferentes. As tabelas e os conjuntos são calculados pelo próprio programa.

### Parte do scanner

Mostre a opção 4 e escolha uma linha da declaração. Aponte o lexema, sua classe e o terminal. Explique a regex de identificadores e por que `12abc` é rejeitado. Destaque que comentários e espaços não geram tokens e que o marcador final é acrescentado pelo scanner.

### Parte LL1

Mostre as transformações do documento e duas células da tabela, especialmente a inicialização opcional. Explique FIRST/FOLLOW com `Tipo` e `Inicializacao`. Execute LL(1) com passos e localize um MATCH. Não tente ler todas as 173 células durante a apresentação.

### Parte SLR1

Mostre I0 e a posição do ponto. Explique CLOSURE, GOTO e a redução condicionada a FOLLOW. Execute SLR(1) com passos e localize um SHIFT e um REDUCE. Ressalte que REDUCE não consome um novo token.

### Demonstração final

Execute o exemplo 01 pelos dois métodos e, em seguida, o exemplo 09 para mostrar `for` e `do/while`. Depois carregue os exemplos 04 e 05 para mostrar erros de naturezas diferentes. Se houver tempo, use o exemplo 08 para explicar a ausência de análise semântica. Antes da aula, ensaie os caminhos dos arquivos e deixe os relatórios prontos para consulta.

<!-- PAGE -->

## 15 Revisão e leituras

### O que a equipe deve conseguir responder

**Lexema e token são iguais?** O lexema é o texto da entrada. O token é o registro que representa essa ocorrência e informa sua categoria, terminal e posição.

**Por que separar scanner e parser?** O scanner reconhece unidades como identificadores e números. O parser verifica a estrutura formada pelas unidades, usando as produções da linguagem.

**O que é o 1 de LL(1)?** A escolha utiliza um token de lookahead. A entrada é lida da esquerda para a direita, seguindo uma derivação mais à esquerda.

**Para que serve FOLLOW na produção vazia?** Ele indica diante de quais terminais é permitido escolher epsilon, pois esses terminais podem vir depois do não terminal.

**Qual a diferença principal entre os métodos?** LL(1) expande não terminais até casar os tokens. SLR(1) desloca tokens e reduz sequências reconhecidas até chegar ao símbolo inicial.

**Por que SLR usa itens LR(0)?** Os estados registram a posição do ponto nas produções. O lookahead entra na seleção da ação, sobretudo ao limitar as reduções com FOLLOW.

**Apenas retirar recursão torna a gramática LL(1)?** Não. Também é necessário verificar as escolhas com FIRST/FOLLOW e construir a tabela sem conflitos.

**Como se comprova que as tabelas não têm conflitos?** Os construtores rejeitam duas decisões diferentes na mesma célula. As gramáticas entregues constroem suas tabelas sem esse erro, e testes usam gramáticas conflitantes para verificar o mecanismo.

**Por que não há conversor automático de gramática ambígua?** A equipe tem três integrantes, e essa implementação é exigida apenas de equipes com cinco ou seis pessoas. A preparação das gramáticas utilizadas está documentada.

### Leituras de apoio

As explicações operacionais deste guia correspondem ao código e aos relatórios entregues. Para aprofundar os conceitos, consulte materiais acadêmicos oficiais:

- Allan Gottlieb, New York University, Compilers Class Notes. Seções 4.3, 4.4 e 4.6. https://cs.nyu.edu/~gottlieb/courses/compilers/class-notes.html
- Cornell University, CS 412/413, Introduction to Compilers, lecture 7, Spring 2000. https://www.cs.cornell.edu/courses/cs412/2000SP/lectures/lec07.pdf
- Cornell University, CS 412/413, lecture 9, Spring 2004. https://www.cs.cornell.edu/courses/cs412/2004sp/lectures/lec09.pdf

O enunciado do professor define os requisitos da entrega. As referências acima são apoio conceitual, não código incorporado de bibliotecas de análise sintática.
