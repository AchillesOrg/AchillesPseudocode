<img src="assets/logo.svg" alt="AchillesPseudocode logo" width="128" height="128" />

# AchillesPseudocode (`ka-pseudo` / `apsc`)

> **Executable pseudocode that reads almost exactly like a school algorithm.**

AchillesPseudocode (**KA-Pseudo**) is a zero-dependency Python 3.10+ implementation of standard textbook/exam-style pseudocode (`.pseudo`) featuring:

- **Direct execution** (`ka-pseudo run`)
- **Educational step-by-step tracer** (`ka-pseudo trace`) showing line numbers & variable state changes
- **Signature Achilles Explain Mode** (`ka-pseudo <file.pseudo> --explain` / `ka-pseudo explain`) — offline, deterministic AST-to-English walkthroughs for students
- **Standalone Python compiler** (`ka-pseudo compile --target python`)
- **Interactive multi-line REPL** (`ka-pseudo repl`)

Zero external runtime dependencies — pure Python standard library.

---

## Installation

```bash
pip install -e .
```

This installs both `ka-pseudo` and `apsc` CLI commands. You can also run directly without installing:

```bash
PYTHONPATH=. python3 -m achilles_pseudocode.cli run examples/binary_search.pseudo
```

---

## Quick Install

```sh
curl -fsSL https://hub.mandrusia.tech/AchillesOrg/AchillesPseudocode/raw/main/install.sh | sh
```

## Quick Start

### 1. Run a `.pseudo` algorithm
```bash
ka-pseudo run examples/binary_search.pseudo
# or shorthand:
ka-pseudo examples/binary_search.pseudo
```

### 2. Step-by-step educational trace
```bash
ka-pseudo trace examples/pythagoras.pseudo
```

### 3. Achilles Explain Mode (plain-English walkthrough)
```bash
ka-pseudo examples/calculator.pseudo --explain
# or:
ka-pseudo explain examples/bubble_sort.pseudo
```

### 4. Compile pseudocode to standalone Python
```bash
ka-pseudo compile examples/bubble_sort.pseudo --target python -o bubble_sort.py
python3 bubble_sort.py
```

### 5. Interactive REPL
```bash
ka-pseudo repl
```

---

## Language Reference

### Assignments & I/O
```text
SET x TO 10
y <- 20
z ← x + y          // Unicode left-arrow also supported

OUTPUT "Sum:", z
DISPLAY z
INPUT name
```

### Conditionals
```text
IF score >= 90 THEN
    OUTPUT "A"
ELSE IF score >= 80 THEN
    OUTPUT "B"
ELSE
    OUTPUT "Keep practicing"
ENDIF
```

### Loops
`FOR` loops are **inclusive** of the end bound (standard textbook convention):
```text
FOR i <- 1 TO 10 STEP 2
    OUTPUT i
ENDFOR

WHILE count > 0 DO
    count <- count - 1
ENDWHILE

REPEAT
    attempts <- attempts + 1
UNTIL attempts = 3
```

### Functions & Procedures
```text
FUNCTION fib(n)
    IF n <= 1 THEN
        RETURN n
    ENDIF
    RETURN fib(n - 1) + fib(n - 2)
ENDFUNCTION

PROCEDURE greet(name)
    OUTPUT "Hello,", name
ENDPROCEDURE

CALL greet("Xavi")
```

### Arrays (0-based) & Built-in Functions
Arrays are **0-based** (`arr[0]` is the first element, `arr[LENGTH(arr) - 1]` is the last element) and passed by reference to procedures so in-place algorithms like Bubble Sort work naturally.

- **Arrays**: `LENGTH(arr)`, `APPEND(arr, val)`, `POP(arr)`, `SLICE(arr, start, end)`
- **Arithmetic**: `+`, `-`, `*`, `/`, `DIV` (integer division), `MOD` (modulo), `^` (exponentiation)
- **Boolean & Comparison**: `AND`, `OR`, `NOT`, `=`, `<>`, `!=`, `<`, `<=`, `>`, `>=`
- **Math**: `SQRT(x)`, `ABS(x)`, `FLOOR(x)`, `CEIL(x)`, `ROUND(x[, n])`, `MIN(...)`, `MAX(...)`, `POW(a, b)`
- **Conversion**: `INT(x)`, `FLOAT(x)`, `STR(x)`, `UPPER(s)`, `LOWER(s)`
- **Comments**: `// line comment` or `# line comment`

---

## Included Examples

- [examples/pythagoras.pseudo](examples/pythagoras.pseudo) — Hypotenuse function with `^` and `SQRT`
- [examples/binary_search.pseudo](examples/binary_search.pseudo) — Iterative binary search on a sorted array
- [examples/bubble_sort.pseudo](examples/bubble_sort.pseudo) — In-place bubble sort with early exit
- [examples/calculator.pseudo](examples/calculator.pseudo) — Multi-operator school calculator with zero-division checks

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT License — see [LICENSE](LICENSE).
