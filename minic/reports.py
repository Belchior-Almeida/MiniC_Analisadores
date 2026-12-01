"""Visualização didática e exportação das estruturas realmente calculadas."""
import csv
from pathlib import Path

from .grammar import EOF, EPSILON
from .lexer import (IDENTIFIER_PATTERN, INTEGER_PATTERN, REAL_PATTERN,
                    KEYWORDS, DOUBLE_OPS, SINGLE_OPS, DELIMITERS)


def token_text(tokens):
    lines = ["LINHA:COLUNA | CLASSE | TERMINAL | LEXEMA"]
    lines.extend(f"{t.line}:{t.column} | {t.category} | {t.kind} | {t.lexeme!r}" for t in tokens)
    lines.append("\nCADEIA DE TOKENS\n" + " ".join(t.kind for t in tokens))
    identifiers = sorted({t.lexeme for t in tokens if t.kind == "id"})
    lines.append("\nIDENTIFICADORES ENCONTRADOS\n" + (", ".join(identifiers) or "Nenhum"))
    return "\n".join(lines)


def grammar_text(grammar, augmented=False):
    first_index = 0 if augmented else 1
    lines = [f"GRAMÁTICA {grammar.name}", f"Inicial: {grammar.start}",
             "Não terminais: " + " ".join(sorted(grammar.nonterminals)),
             "Terminais: " + " ".join(sorted(grammar.terminals)),
             f"Vazio: {EPSILON}; marcador de fim: {EOF}", ""]
    lines.extend(f"p{i}: {p}" for i, p in enumerate(grammar.productions, first_index))
    return "\n".join(lines)


def sets_text(grammar):
    lines = [f"FIRST E FOLLOW - {grammar.name}"]
    for n in sorted(grammar.nonterminals):
        lines.append(f"{n}\n  FIRST = {{ {', '.join(sorted(grammar.first[n]))} }}"
                     f"\n  FOLLOW = {{ {', '.join(sorted(grammar.follow[n]))} }}")
    return "\n".join(lines)


def ll1_table_text(parser):
    lines = ["TABELA LL(1) - células preenchidas; demais células indicam erro"]
    for (n, t), index in sorted(parser.table.items()):
        lines.append(f"M[{n}, {t}] = p{index + 1}: {parser.grammar.productions[index]}")
    return "\n".join(lines)


def lr0_text(parser):
    lines = ["COLEÇÃO CANÔNICA LR(0)"]
    for state, items in enumerate(parser.states):
        lines.append(f"\nI{state}")
        lines.extend("  " + parser.item_text(item) for item in sorted(items))
        lines.extend(f"  GOTO(I{state}, {symbol}) = I{target}"
                     for (s, symbol), target in sorted(parser.transitions.items()) if s == state)
    return "\n".join(lines)


def action_label(value):
    return "acc" if value[0] == "acc" else value[0] + str(value[1])


def slr_table_text(parser):
    lines = ["TABELA SLR(1) - sN desloca, rN reduz por pN, acc aceita",
             "Células não listadas indicam erro."]
    lines.extend(f"ACTION[I{s}, {t}] = {action_label(a)}"
                 for (s, t), a in sorted(parser.action.items()))
    lines.append("\nGOTO")
    lines.extend(f"GOTO[I{s}, {n}] = I{target}"
                 for (s, n), target in sorted(parser.goto_table.items()))
    return "\n".join(lines)


def trace_text(result):
    lines = ["PASSO | PILHA (topo à direita) | ENTRADA | AÇÃO"]
    lines.extend(f"{s.number} | {s.stack} | {s.remaining} | {s.action}" for s in result.steps)
    lines.append("\n" + result.message)
    return "\n".join(lines)


def lexical_rules_text():
    return ("REGRAS LÉXICAS\n"
            f"Identificador: {IDENTIFIER_PATTERN}\n"
            f"Inteiro decimal: {INTEGER_PATTERN}\n"
            f"Real decimal: {REAL_PATTERN}\n"
            f"Reservadas: {' '.join(sorted(KEYWORDS))}\n"
            f"Operadores: {' '.join(sorted(DOUBLE_OPS | SINGLE_OPS))}\n"
            f"Delimitadores: {' '.join(sorted(DELIMITERS))}\n"
            "Ignorados: espaço, tabulação, quebras de linha, // e /* ... */.\n"
            "Maior operador primeiro. Sinal + ou - separado do número, salvo no expoente.\n"
            "Identificadores ASCII; palavras reservadas diferenciam maiúsculas de minúsculas.\n"
            "12abc, 1e+, 08, 0x10 e 1.2.3 são erros léxicos.\n"
            "Comentários de bloco não são aninhados. Coluna conta caracteres, tab vale 1.\n")


def export_reports(folder, ll1, slr, source=None):
    """Os relatórios podem ser reconstruídos pelo menu ou pela CLI."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    files = {
        "gramatica_ll1.txt": grammar_text(ll1.grammar),
        "gramatica_slr.txt": grammar_text(slr.original_grammar),
        "gramatica_slr_aumentada.txt": grammar_text(slr.grammar, True),
        "first_follow_ll1.txt": sets_text(ll1.grammar),
        "first_follow_slr.txt": sets_text(slr.grammar),
        "tabela_ll1.txt": ll1_table_text(ll1),
        "itens_lr0.txt": lr0_text(slr),
        "tabela_slr.txt": slr_table_text(slr),
        "regras_lexicas.txt": lexical_rules_text(),
        "resumo.txt": (f"Produções LL(1): {len(ll1.grammar.productions)}\n"
                       f"Células LL(1) preenchidas: {len(ll1.table)}\n"
                       f"Estados LR(0): {len(slr.states)}\n"
                       f"Células ACTION preenchidas: {len(slr.action)}\n"
                       f"Células GOTO preenchidas: {len(slr.goto_table)}\n"
                       "Conflitos LL(1): 0\nConflitos SLR(1): 0\n"
                       "A construção lança GrammarConflict se houver conflito.\n"),
    }
    if source is not None:
        from .lexer import scan, LexicalError
        files["entrada.c"] = source
        try:
            tokens = scan(source)
            files["tokens.txt"] = token_text(tokens)
            files["passos_ll1.txt"] = trace_text(ll1.parse(tokens))
            files["passos_slr.txt"] = trace_text(slr.parse(tokens))
        except LexicalError as exc:
            # Não deixa rastros de uma análise anterior parecerem atuais.
            files["tokens.txt"] = str(exc)
            files["passos_ll1.txt"] = "Não executado: " + str(exc)
            files["passos_slr.txt"] = "Não executado: " + str(exc)
    for name, content in files.items():
        (folder / name).write_text(content + "\n", encoding="utf-8")

    def write_csv(name, rows):
        with (folder / name).open("w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f, delimiter=";").writerows(rows)

    terminals = sorted(ll1.grammar.terminals | {EOF})
    write_csv("tabela_ll1.csv", [["Não terminal"] + terminals] + [
        [n] + [f"p{ll1.table[n, t] + 1}" if (n, t) in ll1.table else ""
               for t in terminals] for n in sorted(ll1.grammar.nonterminals)])
    terminals = sorted(slr.grammar.terminals | {EOF})
    nts = sorted(slr.original_grammar.nonterminals)
    write_csv("tabela_slr.csv", [["Estado"] + ["ACTION " + t for t in terminals]
                               + ["GOTO " + n for n in nts]] + [
        [i] + [action_label(slr.action[i, t]) if (i, t) in slr.action else ""
               for t in terminals] + [slr.goto_table.get((i, n), "") for n in nts]
        for i in range(len(slr.states))])
    return folder.resolve()
