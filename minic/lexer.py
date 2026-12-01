"""Scanner manual: percorre caracteres e usa regex para identificadores e números."""
from dataclasses import dataclass
import re

from .grammar import EOF

KEYWORDS = {"int", "float", "double", "main", "if", "else", "while", "do", "for",
            "return"}
UNSUPPORTED_KEYWORDS = {
    "auto", "break", "case", "char", "const", "continue", "default",
    "enum", "extern", "goto", "inline", "long", "register", "restrict",
    "short", "signed", "sizeof", "static", "struct", "switch", "typedef",
    "union", "unsigned", "void", "volatile", "_Bool", "_Complex", "_Imaginary",
}
DOUBLE_OPS = {"==", "!=", "<=", ">=", "&&", "||"}
UNSUPPORTED_OPS = {"++", "--", "+=", "-=", "*=", "/=", "%=", "<<", ">>",
                   "&=", "|=", "^=", "->"}
SINGLE_OPS = set("+-*/%=!<>")
DELIMITERS = set("(){};")
IDENTIFIER_PATTERN = r"[A-Za-z_][A-Za-z0-9_]*"
INTEGER_PATTERN = r"(?:0|[1-9][0-9]*)"
REAL_PATTERN = (r"(?:(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
                r"|[0-9]+[eE][+-]?[0-9]+)[fF]?")
IDENTIFIER_RE = re.compile(IDENTIFIER_PATTERN)


def letter(c):
    return c in "_abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def digit(c):
    return "0" <= c <= "9"


@dataclass(frozen=True)
class Token:
    kind: str                 # Terminal usado nas gramáticas.
    lexeme: str               # Trecho original do código.
    line: int
    column: int
    category: str             # Classe legível para a apresentação.


class LexicalError(ValueError):
    def __init__(self, message, line, column):
        self.line, self.column = line, column
        super().__init__(f"Erro léxico na linha {line}, coluna {column}: {message}")


def scan(source):
    tokens = []
    pos, line, column = 0, 1, 1

    def advance(end):
        nonlocal pos, line, column
        for c in source[pos:end]:
            if c == "\n":
                line, column = line + 1, 1
            else:
                column += 1
        pos = end

    def emit(kind, end, category):
        tokens.append(Token(kind, source[pos:end], line, column, category))
        advance(end)

    while pos < len(source):
        c = source[pos]
        pair = source[pos:pos + 2]
        if c in " \t\r\n":
            advance(pos + 1)
        elif pair == "//":
            end = source.find("\n", pos + 2)
            advance(len(source) if end < 0 else end)
        elif pair == "/*":
            end = source.find("*/", pos + 2)
            if end < 0:
                raise LexicalError("comentário de bloco sem fechamento */.", line, column)
            advance(end + 2)
        elif letter(c):
            # Expressão regular do identificador: [A-Za-z_][A-Za-z0-9_]*
            end = IDENTIFIER_RE.match(source, pos).end()
            word = source[pos:end]
            if word in UNSUPPORTED_KEYWORDS:
                raise LexicalError(f"palavra reservada {word!r} fora do subconjunto.", line, column)
            if word in KEYWORDS:
                emit(word, end, "PALAVRA_RESERVADA")
            else:
                emit("id", end, "IDENTIFICADOR")
        elif digit(c) or (c == "." and pos + 1 < len(source) and digit(source[pos + 1])):
            # Consome também a cauda inválida: 12abc é um erro, não num_int + id.
            end = pos + 1
            while end < len(source):
                ch = source[end]
                if letter(ch) or digit(ch) or ch == ".":
                    end += 1
                elif ch in "+-" and source[end - 1] in "eE":
                    end += 1
                else:
                    break
            word = source[pos:end]
            if re.fullmatch(INTEGER_PATTERN, word):
                emit("num_int", end, "NUMERO_INTEIRO")
            elif re.fullmatch(REAL_PATTERN, word):
                emit("num_real", end, "NUMERO_REAL")
            else:
                raise LexicalError(f"literal numérico inválido ou não suportado: {word!r}.", line, column)
        elif pair in UNSUPPORTED_OPS:
            raise LexicalError(f"operador {pair!r} fora do subconjunto.", line, column)
        elif pair in DOUBLE_OPS:
            emit(pair, pos + 2, "OPERADOR")
        elif c in SINGLE_OPS:
            emit(c, pos + 1, "OPERADOR")
        elif c in DELIMITERS:
            emit(c, pos + 1, "DELIMITADOR")
        else:
            raise LexicalError(f"caractere não reconhecido: {c!r}.", line, column)

    tokens.append(Token(EOF, EOF, line, column, "FIM_DE_ENTRADA"))
    return tokens
