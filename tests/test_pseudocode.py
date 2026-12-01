"""Comprehensive unittest suite for AchillesPseudocode (KA-Pseudo)."""

from __future__ import annotations

import io
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from achilles_pseudocode import (
    Interpreter,
    LexError,
    ParseError,
    RuntimePseudoError,
    compile_to_python,
    explain_source,
)
from achilles_pseudocode.cli import main as cli_main

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def run_pseudo(source: str, inputs: list[str] | None = None) -> tuple[list[str], Interpreter]:
    it = iter(inputs or [])
    interp = Interpreter(
        input_fn=lambda _prompt="": next(it),
        output_fn=lambda _line: None,
    )
    out = interp.run_source(source)
    return out, interp


class TestCoreLanguage(unittest.TestCase):
    def test_assignments_and_io(self) -> None:
        src = """
        SET a TO 10
        b <- 20
        c ← a + b
        OUTPUT "Total:", c
        DISPLAY a, b
        """
        out, interp = run_pseudo(src)
        self.assertEqual(out, ["Total: 30", "10 20"])
        self.assertEqual(interp.globals.values["c"], 30)

    def test_input_statement(self) -> None:
        src = """
        INPUT name
        OUTPUT "Hello " + name
        """
        out, _ = run_pseudo(src, inputs=["Xavi"])
        self.assertEqual(out, ["Hello Xavi"])

    def test_arithmetic_and_precedence(self) -> None:
        src = """
        OUTPUT 2 + 3 * 4
        OUTPUT (2 + 3) * 4
        OUTPUT 17 DIV 5
        OUTPUT 17 MOD 5
        OUTPUT 2 ^ 3 ^ 2
        OUTPUT -2 ^ 2
        """
        out, _ = run_pseudo(src)
        self.assertEqual(out, ["14", "20", "3", "2", "512", "-4"])

    def test_booleans_and_comparisons(self) -> None:
        src = """
        OUTPUT 5 = 5
        OUTPUT 5 <> 3
        OUTPUT 5 != 5
        OUTPUT TRUE AND FALSE
        OUTPUT TRUE OR FALSE
        OUTPUT NOT FALSE
        OUTPUT 3 < 5 AND 5 <= 5 AND 6 > 4 AND 4 >= 4
        """
        out, _ = run_pseudo(src)
        self.assertEqual(out, ["TRUE", "TRUE", "FALSE", "FALSE", "TRUE", "TRUE", "TRUE"])

    def test_conditionals_if_elseif_else(self) -> None:
        src = """
        FUNCTION grade(score)
            IF score >= 90 THEN
                RETURN "A"
            ELSE IF score >= 80 THEN
                RETURN "B"
            ELSEIF score >= 70 THEN
                RETURN "C"
            ELSE
                RETURN "F"
            ENDIF
        ENDFUNCTION
        OUTPUT grade(95), grade(84), grade(72), grade(50)
        """
        out, _ = run_pseudo(src)
        self.assertEqual(out, ["A B C F"])

    def test_for_loops_step_and_countdown(self) -> None:
        src = """
        SET evens TO []
        FOR i <- 2 TO 8 STEP 2
            APPEND(evens, i)
        ENDFOR
        SET down TO []
        FOR j <- 5 TO 1 STEP -2
            APPEND(down, j)
        ENDFOR
        OUTPUT evens
        OUTPUT down
        """
        out, _ = run_pseudo(src)
        self.assertEqual(out, ["[2, 4, 6, 8]", "[5, 3, 1]"])

    def test_while_and_repeat_until(self) -> None:
        src = """
        SET x TO 1
        WHILE x < 16 DO
            x <- x * 2
        ENDWHILE
        OUTPUT x

        SET tries TO 0
        REPEAT
            tries <- tries + 1
        UNTIL tries = 3
        OUTPUT tries
        """
        out, _ = run_pseudo(src)
        self.assertEqual(out, ["16", "3"])

    def test_recursive_function_and_procedure(self) -> None:
        src = """
        FUNCTION fib(n)
            IF n <= 1 THEN
                RETURN n
            ENDIF
            RETURN fib(n - 1) + fib(n - 2)
        ENDFUNCTION

        PROCEDURE greet(who)
            OUTPUT "Hi", who
        ENDPROCEDURE

        CALL greet("Achilles")
        OUTPUT fib(8)
        """
        out, _ = run_pseudo(src)
        self.assertEqual(out, ["Hi Achilles", "21"])

    def test_math_and_array_builtins(self) -> None:
        src = """
        SET arr TO [3, 1, 4]
        APPEND(arr, 1)
        OUTPUT LENGTH(arr)
        OUTPUT SQRT(81)
        OUTPUT ABS(-42)
        OUTPUT FLOOR(3.9)
        OUTPUT CEIL(3.1)
        OUTPUT MIN(arr)
        OUTPUT MAX(arr)
        OUTPUT MIN(10, 4, 7)
        OUTPUT MAX(10, 4, 7)
        """
        out, _ = run_pseudo(src)
        self.assertEqual(out, ["4", "9", "42", "3", "4", "1", "4", "4", "10"])

    def test_two_word_end_keywords(self) -> None:
        src = """
        SET s TO 0
        FOR i <- 1 TO 4
            IF i MOD 2 = 0 THEN
                s <- s + i
            END IF
        END FOR
        OUTPUT s
        """
        out, _ = run_pseudo(src)
        self.assertEqual(out, ["6"])


class TestTracing(unittest.TestCase):
    def test_trace_records_variable_changes(self) -> None:
        src = """
        SET x TO 1
        x <- x + 4
        OUTPUT x
        """
        interp = Interpreter(trace=True, output_fn=lambda _s: None)
        out = interp.run_source(src)
        self.assertEqual(out, ["5"])
        self.assertGreaterEqual(len(interp.trace_events), 3)
        formatted = "\n".join(e.format_line() for e in interp.trace_events)
        self.assertIn("x = 1", formatted)
        self.assertIn("x: 1 -> 5", formatted)
        self.assertIn("OUTPUT >> 5", formatted)

    def test_infinite_loop_guard(self) -> None:
        src = """
        WHILE TRUE DO
            SET x TO 1
        ENDWHILE
        """
        interp = Interpreter(max_steps=50)
        with self.assertRaises(RuntimePseudoError) as ctx:
            interp.run_source(src)
        self.assertIn("maximum limit", str(ctx.exception))


class TestExplainMode(unittest.TestCase):
    def test_explain_source_plain_english(self) -> None:
        src = (EXAMPLES / "pythagoras.pseudo").read_text(encoding="utf-8")
        explanation = explain_source(src, title="pythagoras.pseudo")
        self.assertIn("Achilles Explain Mode: pythagoras.pseudo", explanation)
        self.assertIn("Define function 'hypotenuse'", explanation)
        self.assertIn("square root of", explanation)
        self.assertIn("Set variable 'side_a' to 3", explanation)
        self.assertIn("Display", explanation)

    def test_explain_mode_cli_flag_and_subcommand(self) -> None:
        buf1 = io.StringIO()
        with redirect_stdout(buf1):
            rc1 = cli_main([str(EXAMPLES / "calculator.pseudo"), "--explain"])
        self.assertEqual(rc1, 0)
        self.assertIn("Define function 'calculate'", buf1.getvalue())
        self.assertIn("Define procedure 'show_calculation'", buf1.getvalue())

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = cli_main(["explain", str(EXAMPLES / "calculator.pseudo")])
        self.assertEqual(rc2, 0)
        self.assertEqual(buf1.getvalue(), buf2.getvalue())

    def test_explain_syntax_error_clearly(self) -> None:
        bad = "IF x > 5 THEN\n    OUTPUT x\n"
        explanation = explain_source(bad, title="broken.pseudo")
        self.assertIn("Syntax Issue", explanation)
        self.assertIn("ENDIF", explanation)


class TestExamplesAndCompiler(unittest.TestCase):
    def _verify_example_interpreter_and_compiler(
        self, filename: str, expected_lines: list[str]
    ) -> None:
        path = EXAMPLES / filename
        source = path.read_text(encoding="utf-8")

        # 1. Interpreter
        out, _ = run_pseudo(source)
        self.assertEqual(out, expected_lines, f"Interpreter mismatch on {filename}")

        # 2. Compiled standalone Python
        py_code = compile_to_python(source)
        proc = subprocess.run(
            [sys.executable, "-c", py_code],
            capture_output=True,
            text=True,
            check=True,
        )
        compiled_lines = proc.stdout.strip().splitlines()
        self.assertEqual(compiled_lines, expected_lines, f"Compiler mismatch on {filename}")

    def test_pythagoras_example(self) -> None:
        self._verify_example_interpreter_and_compiler(
            "pythagoras.pseudo",
            ["Side a = 3", "Side b = 4", "Hypotenuse c = 5"],
        )

    def test_binary_search_example(self) -> None:
        self._verify_example_interpreter_and_compiler(
            "binary_search.pseudo",
            ["Found 23 at index 5"],
        )

    def test_bubble_sort_example(self) -> None:
        self._verify_example_interpreter_and_compiler(
            "bubble_sort.pseudo",
            [
                "Before sorting: [64, 34, 25, 12, 22, 11, 90]",
                "After sorting:  [11, 12, 22, 25, 34, 64, 90]",
            ],
        )

    def test_calculator_example(self) -> None:
        self._verify_example_interpreter_and_compiler(
            "calculator.pseudo",
            [
                "=== Achilles Calculator ===",
                "12 + 8 = 20",
                "25 - 9 = 16",
                "6 * 7 = 42",
                "45 / 9 = 5",
                "17 DIV 5 = 3",
                "17 MOD 5 = 2",
                "2 ^ 10 = 1024",
                "10 / 0 = Error: cannot divide by zero",
            ],
        )


class TestErrors(unittest.TestCase):
    def test_lex_error_unterminated_string(self) -> None:
        with self.assertRaises(LexError):
            run_pseudo('OUTPUT "unterminated')

    def test_parse_error_missing_endif(self) -> None:
        with self.assertRaises(ParseError):
            run_pseudo("IF TRUE THEN\nOUTPUT 1")

    def test_runtime_error_undefined_var(self) -> None:
        with self.assertRaises(RuntimePseudoError):
            run_pseudo("OUTPUT missing_var")

    def test_runtime_error_division_by_zero(self) -> None:
        with self.assertRaises(RuntimePseudoError):
            run_pseudo("OUTPUT 10 / 0")

    def test_runtime_error_index_out_of_bounds(self) -> None:
        with self.assertRaises(RuntimePseudoError):
            run_pseudo("SET a TO [1, 2]\nOUTPUT a[5]")


if __name__ == "__main__":
    unittest.main()
