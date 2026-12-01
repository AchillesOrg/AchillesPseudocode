"""Signature Achilles Explain Mode: offline, deterministic AST-to-English explainer."""

from __future__ import annotations

from .ast_nodes import (
    ArrayLiteral,
    AssignStmt,
    BinaryOp,
    BoolLiteral,
    BreakStmt,
    CallExpr,
    CallStmt,
    ContinueStmt,
    Expr,
    ExprStmt,
    ForStmt,
    FunctionDef,
    IfStmt,
    IndexExpr,
    InputStmt,
    NullLiteral,
    NumberLiteral,
    OutputStmt,
    Program,
    RepeatUntilStmt,
    ReturnStmt,
    Stmt,
    StringLiteral,
    UnaryOp,
    Variable,
    WhileStmt,
)
from .errors import PseudoError
from .parser import parse_source


_OP_ENGLISH: dict[str, str] = {
    "+": "plus",
    "-": "minus",
    "*": "times",
    "/": "divided by",
    "DIV": "integer-divided by",
    "MOD": "modulo (remainder when divided by)",
    "^": "raised to the power of",
    "=": "equals",
    "<>": "does not equal",
    "<": "is less than",
    "<=": "is less than or equal to",
    ">": "is greater than",
    ">=": "is greater than or equal to",
    "AND": "and",
    "OR": "or",
}

_BUILTIN_ENGLISH: dict[str, str] = {
    "LENGTH": "the length of",
    "SQRT": "the square root of",
    "ABS": "the absolute value of",
    "FLOOR": "the floor (rounded down) of",
    "CEIL": "the ceiling (rounded up) of",
    "MIN": "the minimum of",
    "MAX": "the maximum of",
    "ROUND": "the rounded value of",
    "INT": "the integer conversion of",
    "FLOAT": "the decimal conversion of",
    "STR": "the text conversion of",
    "UPPER": "the uppercase text of",
    "LOWER": "the lowercase text of",
}


class Explainer:
    """Generates a deterministic, student-friendly English walkthrough from an AST."""

    def __init__(self) -> None:
        self._lines: list[str] = []

    def explain_program(self, program: Program, *, title: str | None = None) -> str:
        self._lines = []
        if title:
            self._lines.append(f"=== Achilles Explain Mode: {title} ===")
        else:
            self._lines.append("=== Achilles Explain Mode ===")

        if not program.statements:
            self._lines.append("(Empty program — nothing to execute.)")
            return "\n".join(self._lines)

        for stmt in program.statements:
            self._explain_stmt(stmt, indent=0)
        return "\n".join(self._lines)

    def _add(self, line: int, indent: int, text: str) -> None:
        prefix = f"Line {line:02d} | {'  ' * indent}"
        self._lines.append(f"{prefix}{text}")

    def _explain_stmt(self, stmt: Stmt, indent: int) -> None:
        if isinstance(stmt, AssignStmt):
            target = self._explain_target(stmt.target)
            val = self._explain_expr(stmt.value)
            self._add(stmt.line, indent, f"Set {target} to {val}.")
            return

        if isinstance(stmt, OutputStmt):
            items = ", ".join(self._explain_expr(v) for v in stmt.values)
            self._add(stmt.line, indent, f"Display {items} on screen.")
            return

        if isinstance(stmt, InputStmt):
            if stmt.prompt is not None:
                prompt_text = self._explain_expr(stmt.prompt)
                self._add(
                    stmt.line,
                    indent,
                    f"Prompt the user with {prompt_text} and store their input in variable '{stmt.variable}'.",
                )
            else:
                self._add(
                    stmt.line,
                    indent,
                    f"Read user input and store it in variable '{stmt.variable}'.",
                )
            return

        if isinstance(stmt, IfStmt):
            for idx, branch in enumerate(stmt.branches):
                cond = self._explain_expr(branch.condition)
                lead = "Check if" if idx == 0 else "Otherwise, check if"
                self._add(branch.line, indent, f"{lead} {cond}:")
                for inner in branch.body:
                    self._explain_stmt(inner, indent + 1)
            if stmt.else_body:
                else_line = stmt.else_body[0].line if stmt.else_body else stmt.line
                self._add(else_line, indent, "Otherwise (if none of the above were true):")
                for inner in stmt.else_body:
                    self._explain_stmt(inner, indent + 1)
            return

        if isinstance(stmt, ForStmt):
            start = self._explain_expr(stmt.start)
            end = self._explain_expr(stmt.end)
            if stmt.step is not None:
                step = self._explain_expr(stmt.step)
                header = (
                    f"Loop '{stmt.variable}' from {start} to {end} (inclusive) "
                    f"in steps of {step}:"
                )
            else:
                header = f"Loop '{stmt.variable}' from {start} to {end} (inclusive):"
            self._add(stmt.line, indent, header)
            for inner in stmt.body:
                self._explain_stmt(inner, indent + 1)
            return

        if isinstance(stmt, WhileStmt):
            cond = self._explain_expr(stmt.condition)
            self._add(stmt.line, indent, f"Repeat while {cond}:")
            for inner in stmt.body:
                self._explain_stmt(inner, indent + 1)
            return

        if isinstance(stmt, RepeatUntilStmt):
            cond = self._explain_expr(stmt.condition)
            self._add(stmt.line, indent, f"Repeat the following steps until {cond}:")
            for inner in stmt.body:
                self._explain_stmt(inner, indent + 1)
            return

        if isinstance(stmt, FunctionDef):
            kind = "procedure" if stmt.is_procedure else "function"
            if stmt.params:
                param_list = ", ".join(f"'{p}'" for p in stmt.params)
                header = f"Define {kind} '{stmt.name}' taking parameter(s) {param_list}:"
            else:
                header = f"Define {kind} '{stmt.name}' taking no parameters:"
            self._add(stmt.line, indent, header)
            for inner in stmt.body:
                self._explain_stmt(inner, indent + 1)
            return

        if isinstance(stmt, CallStmt):
            if stmt.args:
                arg_list = ", ".join(self._explain_expr(a) for a in stmt.args)
                self._add(stmt.line, indent, f"Call '{stmt.name}' with {arg_list}.")
            else:
                self._add(stmt.line, indent, f"Call '{stmt.name}' with no arguments.")
            return

        if isinstance(stmt, ReturnStmt):
            if stmt.value is not None:
                self._add(stmt.line, indent, f"Return {self._explain_expr(stmt.value)} to the caller.")
            else:
                self._add(stmt.line, indent, "Return from the current function/procedure.")
            return

        if isinstance(stmt, BreakStmt):
            self._add(stmt.line, indent, "Exit the current loop immediately.")
            return

        if isinstance(stmt, ContinueStmt):
            self._add(stmt.line, indent, "Skip to the next iteration of the current loop.")
            return

        if isinstance(stmt, ExprStmt):
            self._add(stmt.line, indent, f"Evaluate {self._explain_expr(stmt.expr)}.")
            return

    def _explain_target(self, target: Variable | IndexExpr) -> str:
        if isinstance(target, Variable):
            return f"variable '{target.name}'"
        return f"element at index {self._explain_expr(target.index)} of {self._explain_expr(target.target)}"

    def _explain_expr(self, expr: Expr) -> str:
        if isinstance(expr, NumberLiteral):
            return str(expr.value)
        if isinstance(expr, StringLiteral):
            return f'"{expr.value}"'
        if isinstance(expr, BoolLiteral):
            return "TRUE" if expr.value else "FALSE"
        if isinstance(expr, NullLiteral):
            return "NULL"
        if isinstance(expr, ArrayLiteral):
            if not expr.elements:
                return "an empty array []"
            elems = ", ".join(self._explain_expr(e) for e in expr.elements)
            return f"the array [{elems}]"
        if isinstance(expr, Variable):
            return f"'{expr.name}'"
        if isinstance(expr, IndexExpr):
            return f"item {self._explain_expr(expr.index)} of {self._explain_expr(expr.target)}"
        if isinstance(expr, UnaryOp):
            if expr.op == "NOT":
                return f"not ({self._explain_expr(expr.operand)})"
            if expr.op == "-":
                return f"negative {self._explain_expr(expr.operand)}"
            return self._explain_expr(expr.operand)
        if isinstance(expr, BinaryOp):
            left = self._explain_expr(expr.left)
            right = self._explain_expr(expr.right)
            word = _OP_ENGLISH.get(expr.op, expr.op)
            return f"({left} {word} {right})"
        if isinstance(expr, CallExpr):
            upper = expr.name.upper()
            if upper == "APPEND" and len(expr.args) == 2:
                return (
                    f"append {self._explain_expr(expr.args[1])} "
                    f"to {self._explain_expr(expr.args[0])}"
                )
            if upper in _BUILTIN_ENGLISH:
                args_str = ", ".join(self._explain_expr(a) for a in expr.args)
                return f"{_BUILTIN_ENGLISH[upper]} {args_str}"
            args_str = ", ".join(self._explain_expr(a) for a in expr.args)
            if args_str:
                return f"the result of {expr.name}({args_str})"
            return f"the result of {expr.name}()"
        return str(expr)


def explain_source(source: str, *, title: str | None = None) -> str:
    """Parse pseudocode and return a plain-English explanation (or a clear error diagnosis)."""
    try:
        program = parse_source(source)
    except PseudoError as err:
        lines = [
            f"=== Achilles Explain Mode: Syntax Issue{f' ({title})' if title else ''} ===",
            f"Could not parse the algorithm because of a {err.__class__.__name__}:",
            f"  {err.format_error()}",
        ]
        return "\n".join(lines)

    return Explainer().explain_program(program, title=title)


def explain_error(err: PseudoError, source: str = "") -> str:
    """Format a student-friendly explanation of a syntax or runtime error."""
    lines = [
        f"=== Achilles Explain Mode: {err.__class__.__name__} ===",
        err.format_error(),
    ]
    if err.line is not None and source:
        src_lines = source.splitlines()
        if 1 <= err.line <= len(src_lines):
            lines.append(f"  Code on line {err.line}: {src_lines[err.line - 1].strip()}")
    return "\n".join(lines)
