"""Abstract Syntax Tree (AST) node definitions for AchillesPseudocode."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Node:
    line: int


# --- Expressions ---


@dataclass(frozen=True)
class Expr(Node):
    pass


@dataclass(frozen=True)
class NumberLiteral(Expr):
    value: int | float


@dataclass(frozen=True)
class StringLiteral(Expr):
    value: str


@dataclass(frozen=True)
class BoolLiteral(Expr):
    value: bool


@dataclass(frozen=True)
class NullLiteral(Expr):
    pass


@dataclass(frozen=True)
class ArrayLiteral(Expr):
    elements: list[Expr]


@dataclass(frozen=True)
class Variable(Expr):
    name: str


@dataclass(frozen=True)
class IndexExpr(Expr):
    target: Expr
    index: Expr


@dataclass(frozen=True)
class UnaryOp(Expr):
    op: str  # "-", "+", "NOT"
    operand: Expr


@dataclass(frozen=True)
class BinaryOp(Expr):
    op: str  # "+", "-", "*", "/", "DIV", "MOD", "^", "=", "<>", "<", "<=", ">", ">=", "AND", "OR"
    left: Expr
    right: Expr


@dataclass(frozen=True)
class CallExpr(Expr):
    name: str
    args: list[Expr]


# --- Statements ---


@dataclass(frozen=True)
class Stmt(Node):
    pass


@dataclass(frozen=True)
class Program(Node):
    statements: list[Stmt]


@dataclass(frozen=True)
class AssignStmt(Stmt):
    target: Variable | IndexExpr
    value: Expr
    style: str = "arrow"  # "set" or "arrow"


@dataclass(frozen=True)
class OutputStmt(Stmt):
    values: list[Expr]
    keyword: str = "OUTPUT"


@dataclass(frozen=True)
class InputStmt(Stmt):
    variable: str
    prompt: Expr | None = None


@dataclass(frozen=True)
class IfBranch:
    condition: Expr
    body: list[Stmt]
    line: int


@dataclass(frozen=True)
class IfStmt(Stmt):
    branches: list[IfBranch]
    else_body: list[Stmt] = field(default_factory=list)


@dataclass(frozen=True)
class ForStmt(Stmt):
    variable: str
    start: Expr
    end: Expr
    step: Expr | None
    body: list[Stmt]


@dataclass(frozen=True)
class WhileStmt(Stmt):
    condition: Expr
    body: list[Stmt]


@dataclass(frozen=True)
class RepeatUntilStmt(Stmt):
    body: list[Stmt]
    condition: Expr


@dataclass(frozen=True)
class FunctionDef(Stmt):
    name: str
    params: list[str]
    body: list[Stmt]
    is_procedure: bool = False


@dataclass(frozen=True)
class CallStmt(Stmt):
    name: str
    args: list[Expr]


@dataclass(frozen=True)
class ReturnStmt(Stmt):
    value: Expr | None


@dataclass(frozen=True)
class BreakStmt(Stmt):
    pass


@dataclass(frozen=True)
class ContinueStmt(Stmt):
    pass


@dataclass(frozen=True)
class ExprStmt(Stmt):
    expr: Expr


def format_value(value: Any) -> str:
    """Format a runtime value cleanly in pseudocode style."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, float) and value.is_integer():
        return str(int(value)) if abs(value) < 1e15 else str(value)
    if isinstance(value, list):
        return "[" + ", ".join(format_value(v) for v in value) + "]"
    return str(value)
