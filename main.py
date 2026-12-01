"""Entrada do projeto. Execute python main.py para abrir o menu."""
import argparse
from pathlib import Path
import sys

from minic.grammar import ll1_grammar, slr_grammar
from minic.lexer import LexicalError, scan
from minic.ll1 import LL1Parser
from minic.slr import SLRParser
from minic.reports import (token_text, grammar_text, sets_text, ll1_table_text,
                           lr0_text, slr_table_text, trace_text,
                           lexical_rules_text, export_reports)

ROOT = Path(__file__).resolve().parent

# Preserva acentos, epsilon e o ponto dos itens também em redirecionamentos Windows.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


def read_code(path):
    return Path(path).read_text(encoding="utf-8-sig")


def analyze(source, ll1, slr, method="ambos", trace=False):
    try:
        tokens = scan(source)
    except LexicalError as exc:
        print(exc)
        return False
    if method == "lexico":
        print(token_text(tokens))
        return True
    results = []
    for name, parser in [("ll1", ll1), ("slr", slr)]:
        if method not in ("ambos", name):
            continue
        result = parser.parse(tokens, trace=trace)
        print(trace_text(result) if trace else result.message)
        results.append(result.accepted)
    if len(results) == 2:
        print("Concordância LL(1)/SLR(1): " + ("SIM" if results[0] == results[1] else "NÃO"))
    return all(results)


def menu(ll1, slr):
    source = read_code(ROOT / "exemplos" / "01_demonstracao.c")
    label = "exemplos/01_demonstracao.c"
    while True:
        print(f"\nMINIC - SCANNER / LL(1) / SLR(1)\nEntrada atual: {label}")
        print("1 - Carregar arquivo .c\n2 - Digitar código\n3 - Ver código atual")
        print("4 - Scanner e cadeia de tokens\n5 - Analisar com LL(1)")
        print("6 - Analisar com SLR(1)\n7 - Analisar com ambos")
        print("8 - Gramáticas, FIRST/FOLLOW e tabelas\n9 - Exportar relatórios")
        print("10 - Listar exemplos\n0 - Sair")
        try:
            option = input("Opção: ").strip()
            if option == "0":
                return 0
            if option == "1":
                path = input("Caminho do arquivo: ").strip().strip('"')
                new_source = read_code(path)
                source, label = new_source, path
                print("Arquivo carregado.")
            elif option == "2":
                print("Digite o programa. Termine com uma linha contendo apenas FIM.")
                lines = []
                while True:
                    line = input()
                    if line == "FIM":
                        break
                    lines.append(line)
                source, label = "\n".join(lines), "código digitado"
            elif option == "3":
                print(source)
            elif option in {"4", "5", "6", "7"}:
                method = {"4": "lexico", "5": "ll1", "6": "slr", "7": "ambos"}[option]
                trace = method != "lexico" and input("Mostrar passos? [s/N]: ").strip().lower() == "s"
                analyze(source, ll1, slr, method, trace)
            elif option == "8":
                print("1 - Regras léxicas\n2 - Gramática LL(1)\n3 - FIRST/FOLLOW LL(1)")
                print("4 - Tabela LL(1)\n5 - Gramática SLR(1) aumentada")
                print("6 - FIRST/FOLLOW SLR(1)\n7 - Itens LR(0)\n8 - Tabela ACTION/GOTO")
                choice = input("Estrutura: ").strip()
                displays = {
                    "1": lexical_rules_text,
                    "2": lambda: grammar_text(ll1.grammar),
                    "3": lambda: sets_text(ll1.grammar),
                    "4": lambda: ll1_table_text(ll1),
                    "5": lambda: grammar_text(slr.grammar, True),
                    "6": lambda: sets_text(slr.grammar),
                    "7": lambda: lr0_text(slr),
                    "8": lambda: slr_table_text(slr),
                }
                print(displays[choice]() if choice in displays else "Opção inválida.")
            elif option == "9":
                path = input("Pasta de saída [relatorios]: ").strip() or "relatorios"
                print("Relatórios em:", export_reports(path, ll1, slr, source))
            elif option == "10":
                for p in sorted((ROOT / "exemplos").glob("*.c")):
                    print(p)
            else:
                print("Opção inválida.")
        except (OSError, UnicodeError, ValueError) as exc:
            print("Não foi possível concluir:", exc)


def main():
    cli = argparse.ArgumentParser(description="Scanner e parsers LL(1)/SLR(1) para um subconjunto de C.")
    cli.add_argument("arquivo", nargs="?", help="Arquivo .c; sem arquivo, abre o menu.")
    cli.add_argument("--metodo", choices=["lexico", "ll1", "slr", "ambos"], default="ambos")
    cli.add_argument("--passos", action="store_true", help="Mostra o histórico das pilhas.")
    cli.add_argument("--exportar", metavar="PASTA", help="Grava gramáticas, tabelas e passos em TXT/CSV.")
    args = cli.parse_args()
    ll1, slr = LL1Parser(ll1_grammar()), SLRParser(slr_grammar())
    try:
        if args.arquivo:
            source = read_code(args.arquivo)
            ok = analyze(source, ll1, slr, args.metodo, args.passos)
            if args.exportar:
                print("Relatórios em:", export_reports(args.exportar, ll1, slr, source))
            return 0 if ok else 1
        if args.exportar:
            print("Relatórios em:", export_reports(args.exportar, ll1, slr))
            return 0
        return menu(ll1, slr)
    except (OSError, UnicodeError) as exc:
        print("Erro de leitura/escrita:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (EOFError, KeyboardInterrupt):
        print("\nEncerrado.")
