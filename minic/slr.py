"""CLOSURE, GOTO, coleção canônica LR(0), ACTION/GOTO e parser SLR(1)."""
from .grammar import Grammar, EOF
from .parsing import (GrammarConflict, ParseResult, validate_tokens,
                      record, error_message)


class SLRParser:
    def __init__(self, grammar):
        self.original_grammar = grammar
        augmented = grammar.start + "_aumentado"
        while augmented in grammar.nonterminals | grammar.terminals:
            augmented += "_"
        self.grammar = Grammar(augmented, [(augmented, (grammar.start,))] +
                               [(p.lhs, p.rhs) for p in grammar.productions], "SLR(1) aumentada")
        self.states = []
        self.transitions = {}
        self.action = {}
        self.goto_table = {}
        self._canonical_collection()
        self._build_tables()

    def closure(self, items):
        """Item = (índice da produção, posição do ponto)."""
        result = set(items)
        pending = list(result)
        while pending:
            index, dot = pending.pop()
            p = self.grammar.productions[index]
            if dot < len(p.rhs) and p.rhs[dot] in self.grammar.nonterminals:
                for rule_index in self.grammar.by_lhs[p.rhs[dot]]:
                    item = (rule_index, 0)
                    if item not in result:
                        result.add(item)
                        pending.append(item)
        return frozenset(result)

    def goto(self, items, symbol):
        moved = {(i, dot + 1) for i, dot in items
                 if dot < len(self.grammar.productions[i].rhs)
                 and self.grammar.productions[i].rhs[dot] == symbol}
        return self.closure(moved) if moved else frozenset()

    def _canonical_collection(self):
        first = self.closure({(0, 0)})
        self.states = [first]
        indexes = {first: 0}
        current = 0
        while current < len(self.states):
            items = self.states[current]
            symbols = {self.grammar.productions[i].rhs[dot] for i, dot in items
                       if dot < len(self.grammar.productions[i].rhs)}
            # Ordenação fixa: IDs de estados reproduzíveis.
            for symbol in sorted(symbols):
                target = self.goto(items, symbol)
                if target not in indexes:
                    indexes[target] = len(self.states)
                    self.states.append(target)
                self.transitions[current, symbol] = indexes[target]
            current += 1

    def _put_action(self, state, terminal, value):
        key = (state, terminal)
        if key in self.action and self.action[key] != value:
            raise GrammarConflict(f"Conflito SLR(1) em I{state}, {terminal!r}: "
                                  f"{self.action[key]} / {value}")
        self.action[key] = value

    def _build_tables(self):
        for (state, symbol), target in sorted(self.transitions.items()):
            if symbol in self.grammar.terminals:
                self._put_action(state, symbol, ("s", target))
            else:
                self.goto_table[state, symbol] = target
        for state, items in enumerate(self.states):
            for index, dot in sorted(items):
                p = self.grammar.productions[index]
                if dot != len(p.rhs):
                    continue
                if index == 0:
                    self._put_action(state, EOF, ("acc", 0))
                else:
                    # SLR: reduz apenas nos terminais de FOLLOW(lhs).
                    for token in sorted(self.grammar.follow[p.lhs]):
                        self._put_action(state, token, ("r", index))

    def item_text(self, item):
        index, dot = item
        p = self.grammar.productions[index]
        rhs = list(p.rhs)
        rhs.insert(dot, "·")
        return f"p{index}: {p.lhs} -> {' '.join(rhs)}"

    def parse(self, tokens, trace=True):
        validate_tokens(tokens)
        states, symbols = [0], []
        pos, steps = 0, []
        while True:
            token = tokens[pos]
            state = states[-1]
            snapshot = str(states[0]) + "".join(
                f" {symbol} {s}" for symbol, s in zip(symbols, states[1:]))
            action = self.action.get((state, token.kind))
            if action is None:
                expected = {t for (s, t) in self.action if s == state}
                message = error_message("SLR(1)", token, expected)
                record(steps, trace, snapshot, tokens, pos, message)
                return ParseResult(False, message, steps, pos)
            kind, value = action
            if kind == "s":
                record(steps, trace, snapshot, tokens, pos,
                       f"SHIFT s{value}: {token.lexeme!r}")
                symbols.append(token.kind)
                states.append(value)
                pos += 1
            elif kind == "r":
                p = self.grammar.productions[value]
                record(steps, trace, snapshot, tokens, pos, f"REDUCE r{value}: {p}")
                count = len(p.rhs)
                if count:  # Epsilon remove zero símbolos e zero estados.
                    del symbols[-count:]
                    del states[-count:]
                target = self.goto_table.get((states[-1], p.lhs))
                if target is None:
                    raise RuntimeError("GOTO ausente após redução.")
                symbols.append(p.lhs)
                states.append(target)
            else:
                record(steps, trace, snapshot, tokens, pos, "ACEITAR")
                return ParseResult(True, "Programa aceito pelo SLR(1).", steps, pos)
