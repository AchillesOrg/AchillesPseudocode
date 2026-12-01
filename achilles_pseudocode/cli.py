"""Command-line interface and interactive REPL for AchillesPseudocode (KA-Pseudo)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .ast_nodes import format_value
from .compiler import compile_to_python
from .errors import PseudoError
from .explainer import explain_error, explain_source
from .interpreter import Interpreter, TraceEvent
from .lexer import TokenType, tokenize

_SUBCOMMANDS = {"run", "trace", "explain", "compile", "repl"}

_BLOCK_OPENERS = {
    TokenType.IF,
    TokenType.FOR,
    TokenType.WHILE,
    TokenType.REPEAT,
    TokenType.FUNCTION,
    TokenType.PROCEDURE,
}
_BLOCK_CLOSERS = {
    TokenType.ENDIF,
    TokenType.ENDFOR,
    TokenType.ENDWHILE,
    TokenType.UNTIL,
    TokenType.ENDFUNCTION,
    TokenType.ENDPROCEDURE,
}


def _read_source(file_path: str) -> tuple[str, Path]:
    path = Path(file_path)
    if not path.is_file():
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)
    return path.read_text(encoding="utf-8"), path


def _cmd_run(file_path: str, *, max_steps: int = 100_000, show_explain: bool = False) -> int:
    source, path = _read_source(file_path)
    if show_explain:
        print(explain_source(source, title=path.name))
        print()
    interp = Interpreter(max_steps=max_steps)
    try:
        interp.run_source(source)
    except PseudoError as err:
        print(explain_error(err, source), file=sys.stderr)
        return 1
    return 0


def _cmd_trace(file_path: str, *, max_steps: int = 100_000) -> int:
    source, path = _read_source(file_path)
    print(f"=== Achilles Step-Trace: {path.name} ===")

    def on_trace(event: TraceEvent) -> None:
        print(event.format_line())

    interp = Interpreter(
        trace=True,
        max_steps=max_steps,
        output_fn=lambda _line: None,  # outputs are shown inline in the trace
        trace_fn=on_trace,
    )
    try:
        interp.run_source(source)
    except PseudoError as err:
        print(explain_error(err, source), file=sys.stderr)
        return 1

    print(f"=== Trace complete ({interp.step_count} steps) ===")
    return 0


def _cmd_explain(file_path: str) -> int:
    source, path = _read_source(file_path)
    print(explain_source(source, title=path.name))
    return 0


def _cmd_compile(file_path: str, *, target: str = "python", output_path: str | None = None) -> int:
    if target.lower() != "python":
        print(f"Error: Unsupported compile target {target!r}. Supported: python", file=sys.stderr)
        return 1
    source, _ = _read_source(file_path)
    try:
        py_code = compile_to_python(source)
    except PseudoError as err:
        print(explain_error(err, source), file=sys.stderr)
        return 1

    if output_path:
        Path(output_path).write_text(py_code, encoding="utf-8")
        print(f"Compiled {file_path} -> {output_path}")
    else:
        sys.stdout.write(py_code)
    return 0


def _block_depth_delta(line: str) -> int:
    """Estimate net block nesting change for multi-line REPL input."""
    try:
        tokens = tokenize(line)
    except PseudoError:
        return 0
    delta = 0
    i = 0
    while i < len(tokens):
        tt = tokens[i].type
        if tt == TokenType.END and i + 1 < len(tokens) and tokens[i + 1].type in (
            TokenType.IF,
            TokenType.FOR,
            TokenType.WHILE,
            TokenType.FUNCTION,
            TokenType.PROCEDURE,
        ):
            delta -= 1
            i += 2
            continue
        if tt == TokenType.ELSE and i + 1 < len(tokens) and tokens[i + 1].type == TokenType.IF:
            # ELSE IF continues an existing IF block
            i += 2
            continue
        if tt in _BLOCK_OPENERS:
            delta += 1
        elif tt in _BLOCK_CLOSERS:
            delta -= 1
        i += 1
    return delta


def _cmd_repl() -> int:
    print(f"AchillesPseudocode (KA-Pseudo) v{__version__} REPL")
    print("Type pseudocode statements, or :help, :vars, :trace, :reset, :quit.")

    trace_on = False
    interp = Interpreter(trace=trace_on, trace_fn=lambda ev: print(ev.format_line()))
    buffer: list[str] = []
    depth = 0

    while True:
        prompt = "ka-pseudo> " if not buffer else "      ...> "
        try:
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print()
            break

        stripped = line.strip()
        if not buffer and not stripped:
            continue

        if not buffer and stripped.startswith(":"):
            cmd = stripped.lower()
            if cmd in (":q", ":quit", ":exit"):
                break
            if cmd == ":help":
                print("REPL commands:")
                print("  :vars   - Show all global variables")
                print("  :trace  - Toggle step-by-step tracing")
                print("  :reset  - Reset interpreter state")
                print("  :quit   - Exit the REPL")
                continue
            if cmd == ":vars":
                if not interp.globals.values:
                    print("(no variables defined)")
                else:
                    for k, v in interp.globals.values.items():
                        print(f"  {k} = {format_value(v)}")
                continue
            if cmd == ":trace":
                trace_on = not trace_on
                interp.trace = trace_on
                print(f"Trace mode: {'ON' if trace_on else 'OFF'}")
                continue
            if cmd == ":reset":
                interp = Interpreter(trace=trace_on, trace_fn=lambda ev: print(ev.format_line()))
                print("Interpreter state reset.")
                continue
            print(f"Unknown command {stripped!r}. Type :help for options.")
            continue

        buffer.append(line)
        depth += _block_depth_delta(line)
        if depth > 0:
            continue

        snippet = "\n".join(buffer)
        buffer = []
        depth = 0
        try:
            interp.run_source(snippet)
        except PseudoError as err:
            print(explain_error(err, snippet))

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ka-pseudo",
        description="AchillesPseudocode (KA-Pseudo): executable pseudocode, step-tracer, explainer, and Python compiler.",
    )
    parser.add_argument(
        "-V", "--version", action="version", version=f"AchillesPseudocode {__version__}"
    )

    sub = parser.add_subparsers(dest="command")

    # run
    p_run = sub.add_parser("run", help="Execute a .pseudo file")
    p_run.add_argument("file", help="Path to the .pseudo source file")
    p_run.add_argument("--explain", action="store_true", help="Print plain-English explanation before running")
    p_run.add_argument("--max-steps", type=int, default=100_000, help="Maximum execution steps (default: 100000)")

    # trace
    p_trace = sub.add_parser("trace", help="Run with educational step-by-step variable tracing")
    p_trace.add_argument("file", help="Path to the .pseudo source file")
    p_trace.add_argument("--max-steps", type=int, default=100_000, help="Maximum execution steps (default: 100000)")

    # explain
    p_explain = sub.add_parser("explain", help="Explain a .pseudo file line-by-line in plain English")
    p_explain.add_argument("file", help="Path to the .pseudo source file")

    # compile
    p_compile = sub.add_parser("compile", help="Compile a .pseudo file to standalone Python")
    p_compile.add_argument("file", help="Path to the .pseudo source file")
    p_compile.add_argument("--target", default="python", help="Target language (default: python)")
    p_compile.add_argument("-o", "--output", default=None, help="Output file path (prints to stdout if omitted)")

    # repl
    sub.add_parser("repl", help="Start an interactive pseudocode REPL")

    return parser


def main(argv: list[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)

    # Support shorthand: `ka-pseudo file.pseudo` and `ka-pseudo file.pseudo --explain`
    if raw_args and raw_args[0] not in _SUBCOMMANDS and not raw_args[0].startswith("-"):
        if "--explain" in raw_args[1:]:
            file_arg = raw_args[0]
            return _cmd_explain(file_arg)
        raw_args = ["run", *raw_args]

    parser = build_parser()
    args = parser.parse_args(raw_args)

    if args.command == "run":
        return _cmd_run(args.file, max_steps=args.max_steps, show_explain=args.explain)
    if args.command == "trace":
        return _cmd_trace(args.file, max_steps=args.max_steps)
    if args.command == "explain":
        return _cmd_explain(args.file)
    if args.command == "compile":
        return _cmd_compile(args.file, target=args.target, output_path=args.output)
    if args.command == "repl":
        return _cmd_repl()

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
