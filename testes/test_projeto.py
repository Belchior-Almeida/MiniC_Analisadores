"""Verificação funcional, estrutural e de integração, somente com unittest."""
import csv
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from minic.grammar import Grammar, EPSILON, EOF, ll1_grammar, slr_grammar
from minic.lexer import LexicalError, Token, scan
from minic.ll1 import LL1Parser
from minic.slr import SLRParser
from minic.parsing import GrammarConflict
from minic.reports import export_reports

ROOT = Path(__file__).resolve().parents[1]


def artificial_tokens(*kinds):
    return [Token(k, k, 1, i + 1, "TESTE") for i, k in enumerate((*kinds, EOF))]


class LexerTests(unittest.TestCase):
    def test_keywords_identifiers_and_numbers(self):
        tokens = scan("int inteiro _x x2 12 12.5 1e3 .5 2. 1.5f 1e-3F")
        self.assertEqual([t.kind for t in tokens], ["int", "id", "id", "id", "num_int"]
                         + ["num_real"] * 6 + [EOF])

    def test_loop_keywords_and_identifier_regex(self):
        tokens = scan("do for while dox for_1")
        self.assertEqual([t.kind for t in tokens], ["do", "for", "while", "id", "id", EOF])
        import re
        from minic.lexer import IDENTIFIER_PATTERN
        for t in scan((ROOT / "exemplos" / "09_lacos.c").read_text(encoding="utf-8")):
            if t.kind == "id":
                self.assertTrue(re.fullmatch(IDENTIFIER_PATTERN, t.lexeme))

    def test_positions_and_comments(self):
        tokens = scan("// início\nint x; /* dois\nlinhas */\nx = 2;")
        self.assertEqual((tokens[0].line, tokens[0].column), (2, 1))
        self.assertEqual((tokens[3].lexeme, tokens[3].line, tokens[3].column), ("x", 4, 1))

    def test_longest_operators(self):
        self.assertEqual([t.kind for t in scan("a>=b && a!=c || a<=d == !0")],
                         ["id", ">=", "id", "&&", "id", "!=", "id", "||",
                          "id", "<=", "id", "==", "!", "num_int", EOF])

    def test_sign_is_not_part_of_literal(self):
        self.assertEqual([t.kind for t in scan("-12 + 3e-2")],
                         ["-", "num_int", "+", "num_real", EOF])

    def test_malformed_numbers_rejected(self):
        for source in ["12abc", "1e+", "1e", "1.2.3", "0x10", "08", "01", "2f"]:
            with self.subTest(source=source), self.assertRaises(LexicalError):
                scan(source)

    def test_unsupported_characters_and_operators(self):
        for source in ["@", "#include", '"texto"', "x++", "x--", "x+=1", "x<<2", "a&b", "switch"]:
            with self.subTest(source=source), self.assertRaises(LexicalError):
                scan(source)

    def test_unclosed_comment_position(self):
        with self.assertRaises(LexicalError) as context:
            scan("\n  /* aberto")
        self.assertEqual((context.exception.line, context.exception.column), (2, 3))

    def test_empty_input(self):
        self.assertEqual(len(scan("")), 1)
        self.assertEqual(scan("")[0].kind, EOF)

    def test_identifier_case_and_ascii(self):
        self.assertEqual([t.kind for t in scan("if If ifx _a")], ["if", "id", "id", "id", EOF])
        with self.assertRaises(LexicalError):
            scan("ação")


class GrammarTests(unittest.TestCase):
    def test_first_follow_nullable_sequence(self):
        g = Grammar("S", [("S", ("A", "B")), ("A", ("a",)), ("A", ()),
                          ("B", ("b",)), ("B", ())])
        self.assertEqual(g.first["S"], {"a", "b", EPSILON})
        self.assertEqual(g.follow["A"], {"b", EOF})
        self.assertEqual(g.follow["B"], {EOF})
        self.assertEqual(g.first_of(()), {EPSILON})
        self.assertTrue(all(EPSILON not in s for s in g.follow.values()))

    def test_first_follow_propagation_chain(self):
        g = Grammar("S", [("S", ("A",)), ("A", ("B",)), ("B", ("c",)), ("B", ())])
        for n in ["S", "A", "B"]:
            self.assertEqual(g.first[n], {"c", EPSILON})
            self.assertEqual(g.follow[n], {EOF})

    def test_first_follow_expression_known(self):
        g = Grammar("E", [("E", ("T", "R")), ("R", ("+", "T", "R")), ("R", ()),
                          ("T", ("id",))])
        self.assertEqual(g.first["E"], {"id"})
        self.assertEqual(g.follow["T"], {"+", EOF})
        self.assertEqual(g.follow["R"], {EOF})

    def test_ll1_conflicts(self):
        for rules in [
            [("S", ("a",)), ("S", ("a", "b"))],
            [("S", ("A", "a")), ("A", ("a",)), ("A", ())],
        ]:
            with self.subTest(rules=rules), self.assertRaises(GrammarConflict):
                LL1Parser(Grammar("S", rules))

    def test_slr_shift_reduce_conflict(self):
        with self.assertRaises(GrammarConflict):
            SLRParser(Grammar("E", [("E", ("E", "+", "E")), ("E", ("id",))]))

    def test_slr_reduce_reduce_conflict(self):
        with self.assertRaises(GrammarConflict):
            SLRParser(Grammar("S", [("S", ("A",)), ("S", ("B",)),
                                    ("A", ("a",)), ("B", ("a",))]))

    def test_lr0_closure_goto_known(self):
        parser = SLRParser(Grammar("S", [("S", ("C", "C")),
                                        ("C", ("c", "C")), ("C", ("d",))]))
        self.assertEqual(parser.states[0], frozenset({(0, 0), (1, 0), (2, 0), (3, 0)}))
        self.assertEqual(len(parser.states), 7)
        self.assertIn((2, 1), parser.goto(parser.states[0], "c"))
        for kinds in [("d", "d"), ("c", "d", "c", "d")]:
            self.assertTrue(parser.parse(artificial_tokens(*kinds), trace=False).accepted)
        self.assertFalse(parser.parse(artificial_tokens("d"), trace=False).accepted)

    def test_epsilon_reduction(self):
        g = Grammar("S", [("S", ("A",)), ("A", ("a", "A")), ("A", ())])
        for parser in [LL1Parser(g), SLRParser(g)]:
            self.assertTrue(parser.parse(artificial_tokens(), trace=False).accepted)
            self.assertTrue(parser.parse(artificial_tokens("a", "a"), trace=False).accepted)

    def test_input_requires_one_final_eof(self):
        for parser in [LL1Parser(ll1_grammar()), SLRParser(slr_grammar())]:
            for tokens in [[], artificial_tokens() + artificial_tokens(), scan("int")[:-1]]:
                with self.subTest(parser=type(parser).__name__), self.assertRaises(ValueError):
                    parser.parse(tokens)


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ll1, cls.slr = LL1Parser(ll1_grammar()), SLRParser(slr_grammar())

    def assert_both(self, source, expected):
        tokens = scan(source)
        for parser in [self.ll1, self.slr]:
            result = parser.parse(tokens, trace=False)
            self.assertEqual(result.accepted, expected, result.message + "\n" + source)

    def test_valid_features(self):
        for body in ["", "int x;", "float f=.5f; double d=2e3; int i=0;",
                     "int x=2; x=(x+3)*4%2;", "if(1){}", "if(1){}else{}",
                     "if(1){if(0){}else{}}else{}", "while(1){int x=2;}",
                     "{} {int x=1;}", "return !0 || 2 < 3 && 4 == 4;",
                     "return 8-3-1;", "return 1 < 2 < 3;", "return - + ! 0;",
                     "int i; for(i=0;i<3;i=i+1){}", "for(int j=0;j<3;j=j+1){x=j;}",
                     "for(;;){}", "for(;x>0;){x=x-1;}", "do{int y=1;}while(0);",
                     "do{}while(1<2 && !0);", "for(i=0;i<2;i=i+1){do{}while(0);}"]:
            with self.subTest(body=body):
                self.assert_both("int main(){" + body + "}", True)

    def test_syntax_errors(self):
        for source in ["", "main(){}", "float main(){}", "int main{}",
                       "int main(){int x=1}", "int main(){x=;}",
                       "int main(){x=2+;}", "int main(){if(1)x=2;}",
                       "int main(){else{}}", "int main(){if(1){}else if(0){}}",
                       "int main(){while(1){x=1;}", "int main(){return;}",
                       "int main(){int x=1;} x=2;", "int main(){} int main(){}",
                       "int main(){int a b;}", "int main(){x=(1+2;}",
                       "int main(){do{}while(1)}", "int main(){do x=1; while(1);}",
                       "int main(){for(i=0;i<3){}}", "int main(){for(i=0;i<3;i=i+1)x=1;}",
                       "int main(){for(i=0;i<3;int k=1){}}", "int main(){do{}}"]:
            with self.subTest(source=source):
                self.assert_both(source, False)

    def test_example_files(self):
        for name in ["01_demonstracao.c", "02_condicionais_aninhadas.c", "03_expressoes.c",
                     "08_limite_semantico.c", "09_lacos.c"]:
            self.assert_both((ROOT / "exemplos" / name).read_text(encoding="utf-8"), True)
        for name in ["05_erro_ponto_virgula.c", "06_erro_condicional.c",
                     "10_erro_do_while.c"]:
            self.assert_both((ROOT / "exemplos" / name).read_text(encoding="utf-8"), False)
        for name in ["04_erro_lexico.c", "07_erro_operador.c"]:
            with self.assertRaises(LexicalError):
                scan((ROOT / "exemplos" / name).read_text(encoding="utf-8"))

    def test_match_covers_every_input_token(self):
        tokens = scan("int main(){return 2+3*4;}")
        result = self.ll1.parse(tokens)
        self.assertEqual(sum(s.action.startswith("MATCH") for s in result.steps), len(tokens) - 1)
        self.assertEqual(result.steps[-1].action, "ACEITAR")
        self.assertEqual(result.consumed, len(tokens) - 1)

    def test_slr_precedence_and_left_associativity(self):
        result = self.slr.parse(scan("int main(){return 2+3*4;}"))
        reductions = [s.action for s in result.steps if s.action.startswith("REDUCE")]
        multiply = next(i for i, a in enumerate(reductions) if "Produto -> Produto * Unario" in a)
        plus = next(i for i, a in enumerate(reductions) if "Soma -> Soma + Produto" in a)
        self.assertLess(multiply, plus)
        result = self.slr.parse(scan("int main(){return 8-3-1;}"))
        subs = [s for s in result.steps if "Soma -> Soma - Produto" in s.action]
        self.assertEqual(len(subs), 2)
        # Primeiro reduz 8-3 enquanto o segundo '-' ainda é o lookahead.
        self.assertTrue(subs[0].remaining.startswith("- num_int"))

    def test_error_reports_position(self):
        for parser in [self.ll1, self.slr]:
            result = parser.parse(scan("int main(){\n int x = ;\n}"))
            self.assertFalse(result.accepted)
            self.assertIn("linha 2, coluna 10", result.message)

    def test_generated_valid_expressions(self):
        rng = random.Random(1711)

        def expr(depth):
            if not depth or rng.random() < .25:
                return rng.choice(["x", "0", "2", "3.5", ".5f", "1e2"])
            if rng.random() < .25:
                return "( " + rng.choice(["!", "-", "+"]) + " " + expr(depth-1) + " )"
            return "(" + expr(depth-1) + " " + rng.choice(
                ["+", "-", "*", "/", "%", "==", "!=", "<", ">=", "&&", "||"]
            ) + " " + expr(depth-1) + ")"

        for _ in range(250):
            self.assert_both("int main(){int x=1; x=" + expr(4) + "; return 0;}", True)

    def test_token_deletion_agreement(self):
        original = scan((ROOT / "exemplos" / "01_demonstracao.c").read_text(encoding="utf-8"))
        for i in range(len(original) - 1):
            tokens = original[:i] + original[i+1:]
            self.assertEqual(self.ll1.parse(tokens, False).accepted,
                             self.slr.parse(tokens, False).accepted, f"Token removido: {i}")

    def test_large_statement_sequence(self):
        # As pilhas são explícitas: não depende da recursão de funções Python.
        self.assert_both("int main(){int x=0;" + "x=x+1;" * 1200 + "return x;}", True)

    def test_export_and_lexical_failure_refresh(self):
        with tempfile.TemporaryDirectory() as folder:
            export_reports(folder, self.ll1, self.slr, "int main(){return 0;}")
            p = Path(folder)
            self.assertIn("ACEITAR", (p / "passos_ll1.txt").read_text(encoding="utf-8"))
            with (p / "tabela_slr.csv").open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.reader(f, delimiter=";"))
            self.assertEqual(len(rows), len(self.slr.states) + 1)
            self.assertEqual(len({len(row) for row in rows}), 1)
            export_reports(folder, self.ll1, self.slr, "int main(){int 12abc;}")
            self.assertIn("Não executado", (p / "passos_slr.txt").read_text(encoding="utf-8"))


class CLITests(unittest.TestCase):
    def run_cli(self, *args, input_text=None):
        env = dict(os.environ, PYTHONUTF8="1")
        return subprocess.run([sys.executable, str(ROOT / "main.py"), *args],
                              input=input_text, capture_output=True, text=True,
                              encoding="utf-8", cwd=ROOT, env=env, timeout=30)

    def test_cli_accepts_and_rejects(self):
        result = self.run_cli("exemplos/01_demonstracao.c")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Concordância LL(1)/SLR(1): SIM", result.stdout)
        result = self.run_cli("exemplos/05_erro_ponto_virgula.c")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Erro sintático", result.stdout)

    def test_cli_missing_file(self):
        result = self.run_cli("arquivo_que_nao_existe.c")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Erro de leitura/escrita", result.stderr)

    def test_cli_lexical_error(self):
        result = self.run_cli("exemplos/04_erro_lexico.c")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Erro léxico", result.stdout)

    def test_menu_and_structures(self):
        # Scanner, duas análises com passos, FIRST/FOLLOW e saída.
        result = self.run_cli(input_text="4\n5\ns\n6\ns\n8\n3\n0\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        for expected in ["CADEIA DE TOKENS", "MATCH", "SHIFT", "REDUCE", "FOLLOW"]:
            self.assertIn(expected, result.stdout)


if __name__ == "__main__":
    unittest.main()
