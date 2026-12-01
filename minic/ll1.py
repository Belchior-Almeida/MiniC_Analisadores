"""Tabela preditiva e algoritmo LL(1) com pilha explícita."""
from .grammar import EOF, EPSILON
from .parsing import (GrammarConflict, ParseResult, validate_tokens,
                      record, error_message)


class LL1Parser:
    def __init__(self, grammar):
        self.grammar = grammar
        self.table = {}
        for index, production in enumerate(grammar.productions):
            first = grammar.first_of(production.rhs)
            lookaheads = first - {EPSILON}
            if EPSILON in first:
                lookaheads |= grammar.follow[production.lhs]
            for token in sorted(lookaheads):
                key = (production.lhs, token)
                if key in self.table and self.table[key] != index:
                    previous = grammar.productions[self.table[key]]
                    raise GrammarConflict(f"Conflito LL(1) em {key}: {previous} / {production}")
                self.table[key] = index

    def parse(self, tokens, trace=True):
        validate_tokens(tokens)
        stack = [EOF, self.grammar.start]  # Topo à direita.
        pos, steps = 0, []
        while stack:
            top, token = stack[-1], tokens[pos]
            snapshot = " ".join(stack)
            if top == EOF and token.kind == EOF:
                record(steps, trace, snapshot, tokens, pos, "ACEITAR")
                return ParseResult(True, "Programa aceito pelo LL(1).", steps, pos)
            if top in self.grammar.nonterminals:
                rule_index = self.table.get((top, token.kind))
                if rule_index is None:
                    expected = {t for (n, t) in self.table if n == top}
                    message = error_message("LL(1)", token, expected)
                    record(steps, trace, snapshot, tokens, pos, message)
                    return ParseResult(False, message, steps, pos)
                p = self.grammar.productions[rule_index]
                record(steps, trace, snapshot, tokens, pos, f"p{rule_index + 1}: {p}")
                stack.pop()
                # Inverte a RHS para processar o símbolo da esquerda primeiro.
                stack.extend(reversed(p.rhs))
            elif top == token.kind:
                record(steps, trace, snapshot, tokens, pos,
                       f"MATCH {top} ({token.lexeme!r})")
                stack.pop()
                pos += 1
            else:
                message = error_message("LL(1)", token, {top})
                record(steps, trace, snapshot, tokens, pos, message)
                return ParseResult(False, message, steps, pos)
        raise RuntimeError("Pilha esvaziada sem aceitação.")
