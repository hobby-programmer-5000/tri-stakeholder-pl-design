"""Deterministic lexer for VeriSpec (.vs) source files."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .ast_nodes import Span


KEYWORDS = {
    "module", "struct", "const", "fn", "effects", "requires", "ensures",
    "let", "var", "if", "else", "while", "for", "in", "parallel_for", "into",
    "return", "break", "continue", "unchecked", "true", "false", "try",
}

MULTI_OPS = {
    "->": "ARROW",
    "..": "DOTDOT",
    "==": "EQEQ",
    "!=": "NEQ",
    "<=": "LTE",
    ">=": "GTE",
    "&&": "AND",
    "||": "OR",
    "<<": "SHL",
    ">>": "SHR",
    "+=": "PLUSEQ",
    "-=": "MINUSEQ",
    "*=": "STAREQ",
}

SINGLE_CHARS = {
    "@": "AT",
    "(": "LPAREN",
    ")": "RPAREN",
    "{": "LBRACE",
    "}": "RBRACE",
    "[": "LBRACKET",
    "]": "RBRACKET",
    ",": "COMMA",
    ":": "COLON",
    ";": "SEMI",
    ".": "DOT",
    "+": "PLUS",
    "-": "MINUS",
    "*": "STAR",
    "/": "SLASH",
    "%": "PERCENT",
    "&": "AMP",
    "|": "PIPE",
    "^": "CARET",
    "!": "BANG",
    "<": "LT",
    ">": "GT",
    "=": "EQ",
}


@dataclass
class Token:
    kind: str
    value: str
    span: Span


class LexError(Exception):
    def __init__(self, code: str, message: str, span: Span, hint: str = ""):
        super().__init__(message)
        self.code = code
        self.message = message
        self.span = span
        self.hint = hint


def tokenize(source: str) -> list[Token]:
    tokens: list[Token] = []
    i = 0
    n = len(source)
    line = 1
    col = 1

    while i < n:
        ch = source[i]
        if ch in " \t\r":
            i += 1
            col += 1
            continue
        if ch == "\n":
            i += 1
            line += 1
            col = 1
            continue
        # Line comment //
        if ch == "/" and i + 1 < n and source[i + 1] == "/":
            while i < n and source[i] != "\n":
                i += 1
                col += 1
            continue
        # Block comment /* ... */
        if ch == "/" and i + 1 < n and source[i + 1] == "*":
            start_span = Span(line, col)
            i += 2
            col += 2
            closed = False
            while i + 1 < n:
                if source[i] == "*" and source[i + 1] == "/":
                    i += 2
                    col += 2
                    closed = True
                    break
                if source[i] == "\n":
                    line += 1
                    col = 1
                else:
                    col += 1
                i += 1
            if not closed:
                raise LexError("E_UNTERMINATED_COMMENT", "Unterminated block comment.", start_span, "Add closing '*/'.")
            continue

        # String literal
        if ch == '"':
            start_span = Span(line, col)
            i += 1
            col += 1
            buf: list[str] = []
            closed = False
            while i < n:
                c = source[i]
                if c == '"':
                    i += 1
                    col += 1
                    closed = True
                    break
                if c == "\\":
                    if i + 1 >= n:
                        break
                    nxt = source[i + 1]
                    esc = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"'}.get(nxt)
                    if esc is None:
                        raise LexError("E_BAD_ESCAPE", f"Unknown string escape '\\{nxt}'.", Span(line, col))
                    buf.append(esc)
                    i += 2
                    col += 2
                    continue
                if c == "\n":
                    raise LexError("E_UNTERMINATED_STRING", "Newline inside string literal.", start_span)
                buf.append(c)
                i += 1
                col += 1
            if not closed:
                raise LexError("E_UNTERMINATED_STRING", "Unterminated string literal.", start_span)
            tokens.append(Token("STR", "".join(buf), start_span))
            continue

        # Number literal (hex or int or float)
        if ch.isdigit():
            start_span = Span(line, col)
            start = i
            if ch == "0" and i + 1 < n and source[i + 1] in "xX":
                i += 2
                col += 2
                while i < n and (source[i] in "0123456789abcdefABCDEF_"):
                    i += 1
                    col += 1
                raw = source[start:i].replace("_", "")
                tokens.append(Token("INT", raw, start_span))
                continue
            while i < n and (source[i].isdigit() or source[i] == "_"):
                i += 1
                col += 1
            is_float = False
            if i < n and source[i] == "." and (i + 1 < n and source[i + 1].isdigit()):
                is_float = True
                i += 1
                col += 1
                while i < n and (source[i].isdigit() or source[i] == "_"):
                    i += 1
                    col += 1
            if i < n and source[i] in "eE":
                is_float = True
                i += 1
                col += 1
                if i < n and source[i] in "+-":
                    i += 1
                    col += 1
                while i < n and source[i].isdigit():
                    i += 1
                    col += 1
            raw = source[start:i].replace("_", "")
            tokens.append(Token("FLOAT" if is_float else "INT", raw, start_span))
            continue

        # Identifier or keyword
        if ch.isalpha() or ch == "_":
            start_span = Span(line, col)
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                i += 1
                col += 1
            word = source[start:i]
            kind = word.upper() if word in KEYWORDS else "IDENT"
            tokens.append(Token(kind, word, start_span))
            continue

        # Two-char operators
        if i + 1 < n and source[i : i + 2] in MULTI_OPS:
            op = source[i : i + 2]
            tokens.append(Token(MULTI_OPS[op], op, Span(line, col)))
            i += 2
            col += 2
            continue

        # Single-char punctuation/operators
        if ch in SINGLE_CHARS:
            tokens.append(Token(SINGLE_CHARS[ch], ch, Span(line, col)))
            i += 1
            col += 1
            continue

        raise LexError("E_UNEXPECTED_CHAR", f"Unexpected character {ch!r}.", Span(line, col))

    tokens.append(Token("EOF", "", Span(line, col)))
    return tokens
