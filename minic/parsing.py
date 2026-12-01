"""Estruturas compartilhadas; não implementam os algoritmos sintáticos."""
from dataclasses import dataclass, field
from .grammar import EOF


class GrammarConflict(ValueError):
    """Uma célula recebeu ações/produções diferentes; construção interrompida."""


@dataclass
class TraceStep:
    number: int
    stack: str
    remaining: str
    action: str


@dataclass
class ParseResult:
    accepted: bool
    message: str
    steps: list[TraceStep] = field(default_factory=list)
    consumed: int = 0


def validate_tokens(tokens):
    if not tokens or tokens[-1].kind != EOF:
        raise ValueError("A cadeia deve terminar com o token $ do scanner.")
    if any(t.kind == EOF for t in tokens[:-1]):
        raise ValueError("Token $ antes do fim da cadeia.")


def record(steps, enabled, stack, tokens, pos, action):
    if enabled:
        remaining = " ".join(t.kind for t in tokens[pos:pos + 16])
        if len(tokens) - pos > 16:
            remaining += f" ... ({len(tokens) - pos} tokens restantes)"
        steps.append(TraceStep(len(steps) + 1, stack, remaining, action))


def error_message(method, token, expected):
    names = ", ".join(sorted(expected)) or "nenhum terminal"
    found = "fim do arquivo" if token.kind == EOF else repr(token.lexeme)
    return (f"Erro sintático {method} na linha {token.line}, coluna {token.column}: "
            f"encontrado {found} ({token.kind}); esperado: {names}.")
