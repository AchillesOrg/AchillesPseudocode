"""AchillesPseudocode (KA-Pseudo): executable textbook pseudocode, step-tracer, explainer, and compiler."""

from .compiler import compile_to_python
from .errors import LexError, ParseError, PseudoError, RuntimePseudoError
from .explainer import explain_error, explain_source
from .interpreter import Interpreter, TraceEvent
from .parser import parse_source

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "Interpreter",
    "TraceEvent",
    "LexError",
    "ParseError",
    "PseudoError",
    "RuntimePseudoError",
    "parse_source",
    "compile_to_python",
    "explain_source",
    "explain_error",
]
