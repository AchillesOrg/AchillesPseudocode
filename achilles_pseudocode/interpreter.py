"""Tree-walking interpreter and educational step-tracer for AchillesPseudocode."""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field
from typing import Any, Callable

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
    format_value,
)
from .errors import RuntimePseudoError
from .parser import parse_source


class _ReturnSignal(Exception):
    def __init__(self, value: Any) -> None:
        self.value = value


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass


@dataclass
class TraceEvent:
    step: int
    line: int
    source: str
    changes: list[str] = field(default_factory=list)
    note: str = ""
    depth: int = 0

    def format_line(self) -> str:
        indent = "  " * self.depth
        header = f"[Step {self.step:03d}] Line {self.line:02d} | {indent}{self.source}"
        details: list[str] = []
        if self.note:
            details.append(self.note)
        if self.changes:
            details.append("state: " + ", ".join(self.changes))
        if details:
            return f"{header}\n{' ' * 21}| {indent}  -> " + " | ".join(details)
        return header


class Environment:
    """Variable scope chain (local frame -> enclosing/global frame)."""

    def __init__(self, parent: Environment | None = None) -> None:
        self.values: dict[str, Any] = {}
        self.parent = parent

    def get(self, name: str, line: int) -> Any:
        if name in self.values:
            return self.values[name]
        if self.parent is not None:
            return self.parent.get(name, line)
        raise RuntimePseudoError(
            f"Undefined variable '{name}'.",
            line=line,
            hint=f"Assign a value first, e.g. SET {name} TO 0 or {name} <- 0.",
        )

    def set(self, name: str, value: Any) -> None:
        self.values[name] = value

    def snapshot(self) -> dict[str, Any]:
        return {k: copy.deepcopy(v) for k, v in self.values.items()}


class Interpreter:
    """Executes AchillesPseudocode ASTs with optional step-by-step tracing."""

    def __init__(
        self,
        *,
        trace: bool = False,
        max_steps: int = 100_000,
        input_fn: Callable[[str], str] | None = None,
        output_fn: Callable[[str], None] | None = None,
        trace_fn: Callable[[TraceEvent], None] | None = None,
    ) -> None:
        self.trace = trace
        self.max_steps = max_steps
        self.input_fn = input_fn or input
        self.output_fn = output_fn or print
        self.trace_fn = trace_fn

        self.globals = Environment()
        self.functions: dict[str, FunctionDef] = {}
        self.source_lines: list[str] = []
        self.step_count = 0
        self.call_depth = 0
        self.trace_events: list[TraceEvent] = []
        self.outputs: list[str] = []

    def run_source(self, source: str) -> list[str]:
        """Parse and execute pseudocode source, returning captured output lines."""
        program = parse_source(source)
        return self.execute_program(program, source=source)

    def execute_program(self, program: Program, *, source: str = "") -> list[str]:
        """Execute a parsed Program AST."""
        if source:
            self.source_lines = source.splitlines()
        start_idx = len(self.outputs)
        for stmt in program.statements:
            self._exec_stmt(stmt, self.globals)
        return self.outputs[start_idx:]

    def _source_at(self, line: int) -> str:
        if 1 <= line <= len(self.source_lines):
            return self.source_lines[line - 1].strip()
        return ""

    def _record_step(
        self,
        line: int,
        before: dict[str, Any] | None = None,
        after: dict[str, Any] | None = None,
        note: str = "",
    ) -> None:
        self.step_count += 1
        if self.step_count > self.max_steps:
            raise RuntimePseudoError(
                f"Execution exceeded maximum limit of {self.max_steps} steps.",
                line=line,
                hint="Check your WHILE, REPEAT, or recursive FUNCTION for an infinite loop.",
            )
        if not self.trace:
            return

        changes: list[str] = []
        if before is not None and after is not None:
            for key, new_val in after.items():
                if key not in before:
                    changes.append(f"{key} = {format_value(new_val)}")
                elif before[key] != new_val:
                    changes.append(
                        f"{key}: {format_value(before[key])} -> {format_value(new_val)}"
                    )

        event = TraceEvent(
            step=self.step_count,
            line=line,
            source=self._source_at(line),
            changes=changes,
            note=note,
            depth=self.call_depth,
        )
        self.trace_events.append(event)
        if self.trace_fn is not None:
            self.trace_fn(event)

    # --- Statement Execution ---

    def _exec_stmt(self, stmt: Stmt, env: Environment) -> None:
        if isinstance(stmt, FunctionDef):
            self.functions[stmt.name] = stmt
            return

        if isinstance(stmt, AssignStmt):
            before = env.snapshot() if self.trace else None
            val = self._eval_expr(stmt.value, env)
            if isinstance(stmt.target, Variable):
                env.set(stmt.target.name, val)
            elif isinstance(stmt.target, IndexExpr):
                container, idx = self._resolve_index_target(stmt.target, env)
                container[idx] = val
            after = env.snapshot() if self.trace else None
            self._record_step(stmt.line, before, after)
            return

        if isinstance(stmt, OutputStmt):
            vals = [format_value(self._eval_expr(v, env)) for v in stmt.values]
            rendered = " ".join(vals)
            self.outputs.append(rendered)
            self._record_step(stmt.line, note=f"OUTPUT >> {rendered}")
            self.output_fn(rendered)
            return

        if isinstance(stmt, InputStmt):
            before = env.snapshot() if self.trace else None
            prompt_text = ""
            if stmt.prompt is not None:
                prompt_text = format_value(self._eval_expr(stmt.prompt, env))
            raw = self.input_fn(prompt_text)
            env.set(stmt.variable, raw)
            after = env.snapshot() if self.trace else None
            self._record_step(stmt.line, before, after, note=f"INPUT << {raw!r}")
            return

        if isinstance(stmt, IfStmt):
            for branch in stmt.branches:
                cond_val = self._is_truthy(self._eval_expr(branch.condition, env))
                self._record_step(
                    branch.line,
                    note=f"condition is {'TRUE' if cond_val else 'FALSE'}",
                )
                if cond_val:
                    for inner in branch.body:
                        self._exec_stmt(inner, env)
                    return
            for inner in stmt.else_body:
                self._exec_stmt(inner, env)
            return

        if isinstance(stmt, ForStmt):
            start_val = self._eval_number(stmt.start, env, "FOR start value")
            end_val = self._eval_number(stmt.end, env, "FOR end value")
            step_val = (
                self._eval_number(stmt.step, env, "FOR step value")
                if stmt.step is not None
                else 1
            )
            if step_val == 0:
                raise RuntimePseudoError(
                    "FOR loop STEP cannot be 0.",
                    line=stmt.line,
                    hint="Use a positive or negative non-zero STEP value.",
                )

            current = start_val
            while (current <= end_val) if step_val > 0 else (current >= end_val):
                before = env.snapshot() if self.trace else None
                env.set(stmt.variable, current)
                after = env.snapshot() if self.trace else None
                self._record_step(stmt.line, before, after)
                try:
                    for inner in stmt.body:
                        self._exec_stmt(inner, env)
                except _BreakSignal:
                    break
                except _ContinueSignal:
                    pass
                current = current + step_val
            return

        if isinstance(stmt, WhileStmt):
            while True:
                cond_val = self._is_truthy(self._eval_expr(stmt.condition, env))
                self._record_step(
                    stmt.line,
                    note=f"WHILE condition is {'TRUE' if cond_val else 'FALSE'}",
                )
                if not cond_val:
                    break
                try:
                    for inner in stmt.body:
                        self._exec_stmt(inner, env)
                except _BreakSignal:
                    break
                except _ContinueSignal:
                    continue
            return

        if isinstance(stmt, RepeatUntilStmt):
            while True:
                try:
                    for inner in stmt.body:
                        self._exec_stmt(inner, env)
                except _BreakSignal:
                    break
                except _ContinueSignal:
                    pass
                cond_val = self._is_truthy(self._eval_expr(stmt.condition, env))
                self._record_step(
                    stmt.condition.line,
                    note=f"UNTIL condition is {'TRUE' if cond_val else 'FALSE'}",
                )
                if cond_val:
                    break
            return

        if isinstance(stmt, CallStmt):
            self._call_function(stmt.name, stmt.args, stmt.line, env)
            return

        if isinstance(stmt, ReturnStmt):
            val = self._eval_expr(stmt.value, env) if stmt.value is not None else None
            self._record_step(stmt.line, note=f"RETURN {format_value(val)}")
            raise _ReturnSignal(val)

        if isinstance(stmt, BreakStmt):
            self._record_step(stmt.line, note="BREAK")
            raise _BreakSignal()

        if isinstance(stmt, ContinueStmt):
            self._record_step(stmt.line, note="CONTINUE")
            raise _ContinueSignal()

        if isinstance(stmt, ExprStmt):
            before = env.snapshot() if self.trace else None
            self._eval_expr(stmt.expr, env)
            after = env.snapshot() if self.trace else None
            self._record_step(stmt.line, before, after)
            return

        raise RuntimePseudoError(f"Unsupported statement: {type(stmt).__name__}", line=stmt.line)

    def _resolve_index_target(self, expr: IndexExpr, env: Environment) -> tuple[list[Any], int]:
        container = self._eval_expr(expr.target, env)
        if not isinstance(container, list):
            raise RuntimePseudoError(
                f"Cannot index into value of type {type(container).__name__}.",
                line=expr.line,
                hint="Only arrays can be modified by index (0-based).",
            )
        idx = self._eval_int_index(expr.index, env, len(container), expr.line)
        return container, idx

    def _eval_int_index(self, idx_expr: Expr, env: Environment, length: int, line: int) -> int:
        raw = self._eval_expr(idx_expr, env)
        if isinstance(raw, bool) or not isinstance(raw, (int, float)) or (
            isinstance(raw, float) and not raw.is_integer()
        ):
            raise RuntimePseudoError(
                f"Array index must be an integer, got {format_value(raw)}.",
                line=line,
            )
        idx = int(raw)
        if idx < 0 or idx >= length:
            raise RuntimePseudoError(
                f"Index {idx} out of bounds for length {length} (indices are 0 to {length - 1}).",
                line=line,
                hint="AchillesPseudocode uses 0-based indexing: first element is at index 0.",
            )
        return idx

    def _eval_number(self, expr: Expr, env: Environment, context: str) -> int | float:
        val = self._eval_expr(expr, env)
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise RuntimePseudoError(
                f"{context} must be a number, got {format_value(val)}.",
                line=expr.line,
            )
        return val

    # --- Expression Evaluation ---

    def _eval_expr(self, expr: Expr, env: Environment) -> Any:
        if isinstance(expr, NumberLiteral):
            return expr.value
        if isinstance(expr, StringLiteral):
            return expr.value
        if isinstance(expr, BoolLiteral):
            return expr.value
        if isinstance(expr, NullLiteral):
            return None
        if isinstance(expr, ArrayLiteral):
            return [self._eval_expr(el, env) for el in expr.elements]
        if isinstance(expr, Variable):
            return env.get(expr.name, expr.line)
        if isinstance(expr, IndexExpr):
            container = self._eval_expr(expr.target, env)
            if not isinstance(container, (list, str)):
                raise RuntimePseudoError(
                    f"Cannot index into value of type {type(container).__name__}.",
                    line=expr.line,
                )
            idx = self._eval_int_index(expr.index, env, len(container), expr.line)
            return container[idx]
        if isinstance(expr, UnaryOp):
            val = self._eval_expr(expr.operand, env)
            if expr.op == "NOT":
                return not self._is_truthy(val)
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise RuntimePseudoError(
                    f"Unary '{expr.op}' requires a number, got {format_value(val)}.",
                    line=expr.line,
                )
            return -val if expr.op == "-" else +val
        if isinstance(expr, BinaryOp):
            return self._eval_binary(expr, env)
        if isinstance(expr, CallExpr):
            return self._call_function(expr.name, expr.args, expr.line, env)

        raise RuntimePseudoError(f"Unsupported expression: {type(expr).__name__}", line=expr.line)

    def _eval_binary(self, expr: BinaryOp, env: Environment) -> Any:
        # Short-circuit boolean operators
        if expr.op == "AND":
            left = self._eval_expr(expr.left, env)
            return self._is_truthy(left) and self._is_truthy(self._eval_expr(expr.right, env))
        if expr.op == "OR":
            left = self._eval_expr(expr.left, env)
            return self._is_truthy(left) or self._is_truthy(self._eval_expr(expr.right, env))

        left = self._eval_expr(expr.left, env)
        right = self._eval_expr(expr.right, env)

        if expr.op == "=":
            return left == right
        if expr.op == "<>":
            return left != right
        if expr.op in ("<", "<=", ">", ">="):
            try:
                if expr.op == "<":
                    return left < right
                if expr.op == "<=":
                    return left <= right
                if expr.op == ">":
                    return left > right
                return left >= right
            except TypeError as exc:
                raise RuntimePseudoError(
                    f"Cannot compare {format_value(left)} and {format_value(right)} with '{expr.op}'.",
                    line=expr.line,
                ) from exc

        if expr.op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return format_value(left) + format_value(right)
            if isinstance(left, list) and isinstance(right, list):
                return left + right
            return self._numeric_pair(left, right, "+", expr.line)[0] + self._numeric_pair(left, right, "+", expr.line)[1]

        lnum, rnum = self._numeric_pair(left, right, expr.op, expr.line)
        if expr.op == "-":
            return lnum - rnum
        if expr.op == "*":
            return lnum * rnum
        if expr.op == "/":
            if rnum == 0:
                raise RuntimePseudoError("Division by zero.", line=expr.line)
            return lnum / rnum
        if expr.op == "DIV":
            if rnum == 0:
                raise RuntimePseudoError("Integer division (DIV) by zero.", line=expr.line)
            return int(lnum // rnum)
        if expr.op == "MOD":
            if rnum == 0:
                raise RuntimePseudoError("Modulo (MOD) by zero.", line=expr.line)
            return lnum % rnum
        if expr.op == "^":
            return lnum ** rnum

        raise RuntimePseudoError(f"Unknown operator '{expr.op}'.", line=expr.line)

    def _numeric_pair(
        self, left: Any, right: Any, op: str, line: int
    ) -> tuple[int | float, int | float]:
        if (
            isinstance(left, bool)
            or isinstance(right, bool)
            or not isinstance(left, (int, float))
            or not isinstance(right, (int, float))
        ):
            raise RuntimePseudoError(
                f"Operator '{op}' requires numbers, got {format_value(left)} and {format_value(right)}.",
                line=line,
            )
        return left, right

    def _is_truthy(self, value: Any) -> bool:
        return bool(value)

    # --- Functions & Built-ins ---

    def _call_function(
        self, name: str, arg_exprs: list[Expr], line: int, env: Environment
    ) -> Any:
        args = [self._eval_expr(a, env) for a in arg_exprs]

        # User-defined function/procedure
        if name in self.functions:
            fn = self.functions[name]
            if len(args) != len(fn.params):
                raise RuntimePseudoError(
                    f"'{name}' expects {len(fn.params)} argument(s), got {len(args)}.",
                    line=line,
                )
            local_env = Environment(parent=self.globals)
            for p, a in zip(fn.params, args):
                local_env.set(p, a)

            arg_str = ", ".join(f"{p}={format_value(a)}" for p, a in zip(fn.params, args))
            self._record_step(line, note=f"CALL {name}({arg_str})")
            self.call_depth += 1
            try:
                for inner in fn.body:
                    self._exec_stmt(inner, local_env)
            except _ReturnSignal as ret:
                return ret.value
            finally:
                self.call_depth -= 1
            return None

        # Built-in functions (case-insensitive)
        upper = name.upper()
        return self._call_builtin(upper, args, line)

    def _call_builtin(self, name: str, args: list[Any], line: int) -> Any:
        def check_arity(expected: int) -> None:
            if len(args) != expected:
                raise RuntimePseudoError(
                    f"Built-in '{name}' expects {expected} argument(s), got {len(args)}.",
                    line=line,
                )

        if name == "LENGTH":
            check_arity(1)
            if not isinstance(args[0], (list, str)):
                raise RuntimePseudoError(
                    f"LENGTH() requires an array or string, got {format_value(args[0])}.",
                    line=line,
                )
            return len(args[0])

        if name == "APPEND":
            check_arity(2)
            if not isinstance(args[0], list):
                raise RuntimePseudoError(
                    "APPEND() first argument must be an array.",
                    line=line,
                )
            args[0].append(args[1])
            return args[0]

        if name == "POP":
            check_arity(1)
            if not isinstance(args[0], list) or len(args[0]) == 0:
                raise RuntimePseudoError("POP() requires a non-empty array.", line=line)
            return args[0].pop()

        if name == "SLICE":
            check_arity(3)
            if not isinstance(args[0], (list, str)):
                raise RuntimePseudoError("SLICE() requires an array or string.", line=line)
            return args[0][int(args[1]) : int(args[2])]

        if name == "SQRT":
            check_arity(1)
            if args[0] < 0:
                raise RuntimePseudoError("SQRT() cannot take a negative number.", line=line)
            return math.sqrt(args[0])

        if name == "ABS":
            check_arity(1)
            return abs(args[0])

        if name == "FLOOR":
            check_arity(1)
            return math.floor(args[0])

        if name == "CEIL":
            check_arity(1)
            return math.ceil(args[0])

        if name == "ROUND":
            if len(args) == 1:
                return round(args[0])
            if len(args) == 2:
                return round(args[0], int(args[1]))
            raise RuntimePseudoError("ROUND() expects 1 or 2 arguments.", line=line)

        if name == "MIN":
            if len(args) == 1 and isinstance(args[0], list):
                if not args[0]:
                    raise RuntimePseudoError("MIN() array cannot be empty.", line=line)
                return min(args[0])
            if len(args) >= 2:
                return min(args)
            raise RuntimePseudoError("MIN() expects an array or 2+ values.", line=line)

        if name == "MAX":
            if len(args) == 1 and isinstance(args[0], list):
                if not args[0]:
                    raise RuntimePseudoError("MAX() array cannot be empty.", line=line)
                return max(args[0])
            if len(args) >= 2:
                return max(args)
            raise RuntimePseudoError("MAX() expects an array or 2+ values.", line=line)

        if name == "POW":
            check_arity(2)
            return args[0] ** args[1]

        if name == "INT":
            check_arity(1)
            try:
                return int(float(args[0])) if isinstance(args[0], str) and "." in args[0] else int(args[0])
            except (ValueError, TypeError) as exc:
                raise RuntimePseudoError(
                    f"Cannot convert {format_value(args[0])} to INT.", line=line
                ) from exc

        if name == "FLOAT":
            check_arity(1)
            try:
                return float(args[0])
            except (ValueError, TypeError) as exc:
                raise RuntimePseudoError(
                    f"Cannot convert {format_value(args[0])} to FLOAT.", line=line
                ) from exc

        if name == "STR":
            check_arity(1)
            return format_value(args[0])

        if name == "UPPER":
            check_arity(1)
            return str(args[0]).upper()

        if name == "LOWER":
            check_arity(1)
            return str(args[0]).lower()

        raise RuntimePseudoError(
            f"Unknown function or procedure '{name}'.",
            line=line,
            hint="Define it with FUNCTION/PROCEDURE, or check the spelling of built-in functions.",
        )
