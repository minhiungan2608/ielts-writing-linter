"""IELTS Writing Linter: thuần code, không gọi LLM."""
from .engine import Linter, lint_essay

__version__ = "0.1.0"
__all__ = ["Linter", "lint_essay", "__version__"]
