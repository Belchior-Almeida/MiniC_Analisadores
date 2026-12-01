"""Gramáticas equivalentes para o subconjunto de C e FIRST/FOLLOW."""
from dataclasses import dataclass

EPSILON = "ε"
EOF = "$"


@dataclass(frozen=True)
class Production:
    lhs: str
    rhs: tuple[str, ...]

    def __str__(self):
        return f"{self.lhs} -> {' '.join(self.rhs) if self.rhs else EPSILON}"


class Grammar:
    def __init__(self, start, rules, name="Gramática"):
        self.start = start
        self.name = name
        self.productions = [Production(lhs, tuple(rhs)) for lhs, rhs in rules]
        self.nonterminals = set(p.lhs for p in self.productions)
        if start not in self.nonterminals:
            raise ValueError("Símbolo inicial sem produção.")
        self.terminals = {s for p in self.productions for s in p.rhs
                          if s not in self.nonterminals}
        if EOF in self.terminals or EPSILON in self.terminals:
            raise ValueError("Use tupla vazia para epsilon e não escreva $ nas regras.")
        self.by_lhs = {n: [] for n in self.nonterminals}
        for index, p in enumerate(self.productions):
            self.by_lhs[p.lhs].append(index)
        self.first = self._first_sets()
        self.follow = self._follow_sets()

    def first_of(self, symbols, first=None):
        """FIRST de uma sequência, inclusive a sequência vazia."""
        first = self.first if first is None else first
        result = set()
        for symbol in symbols:
            values = first[symbol] if symbol in self.nonterminals else {symbol}
            result.update(values - {EPSILON})
            if EPSILON not in values:
                break
        else:
            result.add(EPSILON)
        return result

    def _first_sets(self):
        first = {n: set() for n in self.nonterminals}
        changed = True
        while changed:
            changed = False
            for p in self.productions:
                before = len(first[p.lhs])
                first[p.lhs].update(self.first_of(p.rhs, first))
                changed |= len(first[p.lhs]) != before
        return first

    def _follow_sets(self):
        follow = {n: set() for n in self.nonterminals}
        follow[self.start].add(EOF)
        changed = True
        while changed:
            changed = False
            for p in self.productions:
                for i, symbol in enumerate(p.rhs):
                    if symbol not in self.nonterminals:
                        continue
                    suffix_first = self.first_of(p.rhs[i + 1:])
                    additions = suffix_first - {EPSILON}
                    if EPSILON in suffix_first:
                        additions = additions | follow[p.lhs]
                    before = len(follow[symbol])
                    follow[symbol].update(additions)
                    changed |= len(follow[symbol]) != before
        return follow


def common_rules():
    """Chaves obrigatórias nos corpos de if/else, while, do/while e for."""
    return [
        ("Programa", ("int", "main", "(", ")", "Bloco")),
        ("Bloco", ("{", "Lista", "}")),
        ("Comando", ("Declaracao", ";")),
        ("Comando", ("Atribuicao", ";")),
        ("Comando", ("Condicional",)),
        ("Comando", ("Repeticao",)),
        ("Comando", ("return", "Expr", ";")),
        ("Comando", ("Bloco",)),
        ("Declaracao", ("Tipo", "id", "Inicializacao")),
        ("Tipo", ("int",)), ("Tipo", ("float",)), ("Tipo", ("double",)),
        ("Inicializacao", ("=", "Expr")), ("Inicializacao", ()),
        ("Atribuicao", ("id", "=", "Expr")),
        ("Condicional", ("if", "(", "Expr", ")", "Bloco", "Senao")),
        ("Senao", ("else", "Bloco")), ("Senao", ()),
        ("Repeticao", ("while", "(", "Expr", ")", "Bloco")),
        ("Repeticao", ("do", "Bloco", "while", "(", "Expr", ")", ";")),
        ("Repeticao", ("for", "(", "ParaInicio", ";", "ParaCondicao", ";",
                       "ParaPasso", ")", "Bloco")),
        ("ParaInicio", ("Declaracao",)), ("ParaInicio", ("Atribuicao",)),
        ("ParaInicio", ()),
        ("ParaCondicao", ("Expr",)), ("ParaCondicao", ()),
        ("ParaPasso", ("Atribuicao",)), ("ParaPasso", ()),
        ("Expr", ("Ou",)),
    ]


# Menor para maior precedência. Operadores binários associativos à esquerda.
LEVELS = [
    ("Ou", "E", ("||",)),
    ("E", "Igualdade", ("&&",)),
    ("Igualdade", "Relacao", ("==", "!=")),
    ("Relacao", "Soma", ("<", "<=", ">", ">=")),
    ("Soma", "Produto", ("+", "-")),
    ("Produto", "Unario", ("*", "/", "%")),
]


def expression_atoms():
    return [
        ("Unario", ("!", "Unario")),
        ("Unario", ("-", "Unario")),
        ("Unario", ("+", "Unario")),
        ("Unario", ("Primario",)),
        ("Primario", ("id",)),
        ("Primario", ("num_int",)),
        ("Primario", ("num_real",)),
        ("Primario", ("(", "Expr", ")")),
    ]


def ll1_grammar():
    rules = common_rules() + [("Lista", ("Comando", "Lista")), ("Lista", ())]
    for lhs, lower, operators in LEVELS:
        tail = lhs + "Resto"
        rules.append((lhs, (lower, tail)))
        for op in operators:
            rules.append((tail, (op, lower, tail)))
        rules.append((tail, ()))
    return Grammar("Programa", rules + expression_atoms(), "LL(1)")


def slr_grammar():
    rules = common_rules() + [("Lista", ("Lista", "Comando")), ("Lista", ())]
    for lhs, lower, operators in LEVELS:
        for op in operators:
            rules.append((lhs, (lhs, op, lower)))
        rules.append((lhs, (lower,)))
    return Grammar("Programa", rules + expression_atoms(), "SLR(1)")
