"""Tokenizer (lexer) for AchillesPseudocode (KA-Pseudo)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from .errors import LexError


class TokenType(Enum):
    # Literals & Identifiers
    NUMBER = auto()
    STRING = auto()
    IDENT = auto()

    # Keywords
    SET = auto()
    TO = auto()
    OUTPUT = auto()
    DISPLAY = auto()
    PRINT = auto()
    INPUT = auto()
    READ = auto()
    IF = auto()
    THEN = auto()
    ELSE = auto()
    ELSEIF = auto()
    ENDIF = auto()
    FOR = auto()
    STEP = auto()
    ENDFOR = auto()
    WHILE = auto()
    DO = auto()
    ENDWHILE = auto()
    REPEAT = auto()
    UNTIL = auto()
    FUNCTION = auto()
    ENDFUNCTION = auto()
    PROCEDURE = auto()
    ENDPROCEDURE = auto()
    CALL = auto()
    RETURN = auto()
    BREAK = auto()
    CONTINUE = auto()
    END = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    DIV = auto()
    MOD = auto()
    TRUE = auto()
    FALSE = auto()
    NULL = auto()

    # Operators & Delimiters
    ASSIGN = auto()      # <- or ←
    PLUS = auto()        # +
    MINUS = auto()       # -
    STAR = auto()        # *
    SLASH = auto()       # /
    CARET = auto()       # ^
    EQ = auto()          # = or ==
    NEQ = auto()         # <> or !=
    LT = auto()          # <
    LTE = auto()         # <=
    GT = auto()          # >
    GTE = auto()         # >=
    LPAREN = auto()      # (
    RPAREN = auto()      # )
    LBRACKET = auto()    # [
    RBRACKET = auto()    # ]
    COMMA = auto()       # ,
    COLON = auto()       # :

    # Structure
    NEWLINE = auto()
    EOF = auto()


KEYWORDS: dict[str, TokenType] = {
    "SET": TokenType.SET,
    "TO": TokenType.TO,
    "OUTPUT": TokenType.OUTPUT,
    "DISPLAY": TokenType.DISPLAY,
    "PRINT": TokenType.PRINT,
    "INPUT": TokenType.INPUT,
    "READ": TokenType.READ,
    "IF": TokenType.IF,
    "THEN": TokenType.THEN,
    "ELSE": TokenType.ELSE,
    "ELSEIF": TokenType.ELSEIF,
    "ELIF": TokenType.ELSEIF,
    "ENDIF": TokenType.ENDIF,
    "FOR": TokenType.FOR,
    "STEP": TokenType.STEP,
    "ENDFOR": TokenType.ENDFOR,
    "WHILE": TokenType.WHILE,
    "DO": TokenType.DO,
    "ENDWHILE": TokenType.ENDWHILE,
    "REPEAT": TokenType.REPEAT,
    "UNTIL": TokenType.UNTIL,
    "FUNCTION": TokenType.FUNCTION,
    "ENDFUNCTION": TokenType.ENDFUNCTION,
    "PROCEDURE": TokenType.PROCEDURE,
    "ENDPROCEDURE": TokenType.ENDPROCEDURE,
    "CALL": TokenType.CALL,
    "RETURN": TokenType.RETURN,
    "BREAK": TokenType.BREAK,
    "CONTINUE": TokenType.CONTINUE,
    "END": TokenType.END,
    "AND": TokenType.AND,
    "OR": TokenType.OR,
    "NOT": TokenType.NOT,
    "DIV": TokenType.DIV,
    "MOD": TokenType.MOD,
    "TRUE": TokenType.TRUE,
    "FALSE": TokenType.FALSE,
    "NULL": TokenType.NULL,
    "NONE": TokenType.NULL,
}


@dataclass(frozen=True)
class Token:
    type: TokenType
    value: str
    line: int
    column: int


class Lexer:
    """Converts pseudocode source text into a stream of tokens."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.length = len(source)
        self.pos = 0
        self.line = 1
        self.column = 1

    def _peek(self, offset: int = 0) -> str:
        idx = self.pos + offset
        if idx >= self.length:
            return "\0"
        return self.source[idx]

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []

        while self.pos < self.length:
            ch = self._peek()

            # Horizontal whitespace
            if ch in (" ", "\t", "\r"):
                self._advance()
                continue

            # Newlines
            if ch == "\n":
                line, col = self.line, self.column
                self._advance()
                if not tokens or tokens[-1].type != TokenType.NEWLINE:
                    tokens.append(Token(TokenType.NEWLINE, "\n", line, col))
                continue

            # Comments: // ... or # ...
            if ch == "#" or (ch == "/" and self._peek(1) == "/"):
                while self.pos < self.length and self._peek() != "\n":
                    self._advance()
                continue

            # Strings
            if ch in ('"', "'"):
                tokens.append(self._read_string())
                continue

            # Numbers
            if ch.isdigit() or (ch == "." and self._peek(1).isdigit()):
                tokens.append(self._read_number())
                continue

            # Identifiers and keywords
            if ch.isalpha() or ch == "_":
                tokens.append(self._read_ident_or_keyword())
                continue

            # Unicode arrow ←
            if ch == "←":
                line, col = self.line, self.column
                self._advance()
                tokens.append(Token(TokenType.ASSIGN, "←", line, col))
                continue

            # Two-character operators
            line, col = self.line, self.column
            two = ch + self._peek(1)
            if two == "<-":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.ASSIGN, "<-", line, col))
                continue
            if two == "<>":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.NEQ, "<>", line, col))
                continue
            if two == "!=":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.NEQ, "!=", line, col))
                continue
            if two == "<=":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.LTE, "<=", line, col))
                continue
            if two == ">=":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.GTE, ">=", line, col))
                continue
            if two == "==":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.EQ, "==", line, col))
                continue

            # Single-character tokens
            single_map = {
                "+": TokenType.PLUS,
                "-": TokenType.MINUS,
                "*": TokenType.STAR,
                "/": TokenType.SLASH,
                "^": TokenType.CARET,
                "=": TokenType.EQ,
                "<": TokenType.LT,
                ">": TokenType.GT,
                "(": TokenType.LPAREN,
                ")": TokenType.RPAREN,
                "[": TokenType.LBRACKET,
                "]": TokenType.RBRACKET,
                ",": TokenType.COMMA,
                ":": TokenType.COLON,
            }
            if ch in single_map:
                self._advance()
                tokens.append(Token(single_map[ch], ch, line, col))
                continue

            raise LexError(
                f"Unexpected character {ch!r}.",
                line=line,
                column=col,
                hint="Remove or replace this symbol with a valid pseudocode operator.",
            )

        tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return tokens

    def _read_string(self) -> Token:
        line, col = self.line, self.column
        quote = self._advance()
        chars: list[str] = []
        escape_map = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}

        while self.pos < self.length:
            ch = self._peek()
            if ch == quote:
                self._advance()
                return Token(TokenType.STRING, "".join(chars), line, col)
            if ch == "\n":
                raise LexError(
                    "Unterminated string literal.",
                    line=line,
                    column=col,
                    hint=f"Add a closing {quote} before the end of the line.",
                )
            if ch == "\\":
                self._advance()
                if self.pos >= self.length:
                    break
                nxt = self._advance()
                chars.append(escape_map.get(nxt, nxt))
            else:
                chars.append(self._advance())

        raise LexError(
            "Unterminated string literal.",
            line=line,
            column=col,
            hint=f"Add a closing {quote} to finish the text string.",
        )

    def _read_number(self) -> Token:
        line, col = self.line, self.column
        start = self.pos
        has_dot = False
        while self.pos < self.length:
            ch = self._peek()
            if ch.isdigit():
                self._advance()
            elif ch == "." and not has_dot and self._peek(1).isdigit():
                has_dot = True
                self._advance()
            else:
                break
        return Token(TokenType.NUMBER, self.source[start : self.pos], line, col)

    def _read_ident_or_keyword(self) -> Token:
        line, col = self.line, self.column
        start = self.pos
        while self.pos < self.length and (self._peek().isalnum() or self._peek() == "_"):
            self._advance()
        text = self.source[start : self.pos]
        tok_type = KEYWORDS.get(text.upper(), TokenType.IDENT)
        return Token(tok_type, text, line, col)


def tokenize(source: str) -> list[Token]:
    return Lexer(source).tokenize()
