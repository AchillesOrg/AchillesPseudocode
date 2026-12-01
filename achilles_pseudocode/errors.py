"""Custom exception types for AchillesPseudocode with student-friendly diagnostics."""

from __future__ import annotations


class PseudoError(Exception):
    """Base class for all AchillesPseudocode errors."""

    def __init__(
        self,
        message: str,
        line: int | None = None,
        column: int | None = None,
        hint: str | None = None,
    ) -> None:
        self.message = message
        self.line = line
        self.column = column
        self.hint = hint
        super().__init__(self.format_error())

    def format_error(self) -> str:
        loc = ""
        if self.line is not None:
            loc = f"Line {self.line}"
            if self.column is not None:
                loc += f", Col {self.column}"
            loc += ": "
        base = f"{self.__class__.__name__}: {loc}{self.message}"
        if self.hint:
            base += f"\n  Hint: {self.hint}"
        return base


class LexError(PseudoError):
    """Raised when the lexer encounters invalid characters or unterminated literals."""


class ParseError(PseudoError):
    """Raised when the parser encounters invalid pseudocode syntax."""


class RuntimePseudoError(PseudoError):
    """Raised when an error occurs while executing pseudocode."""
