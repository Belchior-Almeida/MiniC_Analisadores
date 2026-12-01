# Preparação das gramáticas

Este documento explica as decisões anteriores à implementação. O projeto
reconhece um subconjunto de C. A preparação foi feita para essa linguagem
específica; não há conversor universal de gramáticas.

## a Eliminação de ambiguidade

Uma proposta ingênua de comandos seria:

```text
Condicional -> if ( Expr ) Comando
             | if ( Expr ) Comando else Comando
```

A entrada `if (a) if (b) x=1; else x=2;` admite duas associações do `else`
nessa gramática. O subconjunto escolhido exige blocos delimitados por chaves:

```text
Condicional -> if ( Expr ) Bloco
             | if ( Expr ) Bloco else Bloco
Bloco -> { Lista }
```

O fechamento do bloco identifica a qual `if` o `else` pertence. Pela mesma
razão, os corpos de `while`, `do/while` e `for` também são blocos com chaves. Isso é uma
restrição intencional do subconjunto de C, não uma alegação de que a regra
sem chaves foi transformada preservando todas as suas cadeias.

Para as expressões, a proposta `Expr -> Expr op Expr | id | num | ( Expr )`
também é ambígua: `2+3*4` e `8-3-1` admitem mais de uma árvore. A eliminação
dessa ambiguidade exige escolher uma interpretação única. A política adotada
é a precedência e a associatividade de operadores descrita a seguir.
A decisão de desambiguar é a etapa a; sua codificação estrutural é a etapa b.

## b Inclusão de associatividade e precedência

Do operador de menor precedência para o de maior precedência:

| Nível | Operadores | Associação |
| --- | --- | --- |
| Ou | `\|\|` | Esquerda |
| E | `&&` | Esquerda |
| Igualdade | `== !=` | Esquerda |
| Relação | `< <= > >=` | Esquerda |
| Soma | `+ -` binários | Esquerda |
| Produto | `* / %` | Esquerda |
| Unário | `! + -` prefixos | Direita |
| Primário | identificador, número, `( Expr )` | Agrupamento explícito |

Exemplo da gramática não ambígua, ainda com recursão à esquerda:

```text
Expr -> Ou
Ou -> Ou || E | E
E -> E && Igualdade | Igualdade
Igualdade -> Igualdade == Relacao | Igualdade != Relacao | Relacao
Relacao -> Relacao < Soma | Relacao <= Soma
         | Relacao > Soma | Relacao >= Soma | Soma
Soma -> Soma + Produto | Soma - Produto | Produto
Produto -> Produto * Unario | Produto / Unario | Produto % Unario | Unario
Unario -> ! Unario | - Unario | + Unario | Primario
Primario -> id | num_int | num_real | ( Expr )
```

Assim, `2+3*4` agrupa a multiplicação antes da soma e `8-3-1` agrupa
`(8-3)-1`. O SLR utiliza diretamente essa organização. Nenhum dos analisadores
calcula os resultados numéricos; ambos são reconhecedores sintáticos.

## c Eliminação de recursão à esquerda para LL1

A transformação geral utilizada foi:

```text
Antes: A -> A op B | B
Depois: A -> B AResto
        AResto -> op B AResto | ε
```

Aplicação ao nível de soma:

```text
Soma -> Produto SomaResto
SomaResto -> + Produto SomaResto | - Produto SomaResto | ε
```

O mesmo procedimento foi aplicado aos seis níveis de operadores binários.
A lista de comandos também foi reescrita:

```text
Antes: Lista -> Lista Comando | ε
Depois: Lista -> Comando Lista | ε
```

Unários prefixos já têm recursão à direita e não precisam da transformação.
Na gramática final, nenhuma derivação começa novamente pelo próprio
não terminal sem consumir terminais. A ausência de conflitos na tabela
LL(1) é verificada pelo construtor.

A forma da árvore concreta muda quando se usam caudas à direita. Para uma
futura avaliação de `8-3-1`, os elementos de `SomaResto` devem ser acumulados
da esquerda para a direita. A recursão da cauda não deve ser interpretada
como subtração associativa à direita. Este trabalho não constrói AST nem
implementa avaliação, e a gramática SLR explicita a associação à esquerda.

## d Fatoração

Após retirar a recursão à esquerda, os prefixos comuns foram extraídos:

```text
Antes:
Condicional -> if ( Expr ) Bloco
             | if ( Expr ) Bloco else Bloco
Declaracao -> Tipo id | Tipo id = Expr

Depois:
Condicional -> if ( Expr ) Bloco Senao
Senao -> else Bloco | ε
Declaracao -> Tipo id Inicializacao
Inicializacao -> = Expr | ε
```

O cabeçalho do `for` tem três partes opcionais. Escrever cada combinação
como uma alternativa criaria doze regras (3 × 2 × 2 combinações) com o mesmo
prefixo `for (`:

```text
Antes:
Repeticao -> for ( ; ; ) Bloco
           | for ( Declaracao ; ; ) Bloco
           | for ( Atribuicao ; Expr ; Atribuicao ) Bloco
           | ... (demais combinações)

Depois:
Repeticao -> for ( ParaInicio ; ParaCondicao ; ParaPasso ) Bloco
ParaInicio -> Declaracao | Atribuicao | ε
ParaCondicao -> Expr | ε
ParaPasso -> Atribuicao | ε
```

As três alternativas de `Repeticao` começam por terminais distintos
(`while`, `do` e `for`), portanto não exigem nova fatoração. Em `ParaInicio`,
FIRST(Declaracao) = {int, float, double} e FIRST(Atribuicao) = {id} são
disjuntos, e a alternativa vazia é escolhida diante de `;`, que é FOLLOW.

As formas posteriores são as usadas por `common_rules()` em `grammar.py`.
A preparação termina antes da construção das tabelas. A gramática completa,
com as 64 produções LL(1), está em `relatorios_exemplo/gramatica_ll1.txt`.

## Adaptação para SLR1

O parser SLR conserva a recursão à esquerda das expressões e da lista,
mantém os corpos com chaves e usa as formas fatoradas de declaração e
condicional. A gramática original SLR tem 58 produções.

O construtor adiciona `Programa_aumentado -> Programa` como p0, calcula
FIRST/FOLLOW da gramática aumentada e gera CLOSURE, GOTO e os itens LR(0).
Reduções de `A -> α` são inseridas apenas nas colunas de FOLLOW(A).

Não há resolução silenciosa de conflitos. Duas ações diferentes na mesma
célula geram `GrammarConflict`. Para as gramáticas entregues foram obtidos
173 campos preenchidos na tabela LL(1), 111 estados LR(0), 736 campos ACTION
e 153 campos GOTO, sem conflitos.

## Conferência da equivalência

As gramáticas compartilham regras de comandos e níveis de operadores.
LL(1) usa caudas, enquanto SLR usa recursão à esquerda. As transformações
de expressão e lista preservam as sequências de terminais reconhecidas.
Os testes exercitam as duas com o mesmo scanner e comparam suas decisões.
Testes fornecem evidência funcional; a justificativa estrutural da
equivalência é a transformação de cada regra descrita neste documento.
