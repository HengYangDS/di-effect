"""Contracts Layer: Result Contract - Basics.

Architecture Layer: Contracts (Core Runtime)
Contract: Result[E, T] - explicit error handling without exceptions
Reference: ADR-023 (Result boundaries), ADR-028 (Error taxonomy)

This example demonstrates Result[E, T] monad for explicit error handling:
- Success(value: T) for successful operations
- Failure(error: E) for business errors (not exceptions)
- Type-safe error handling without try/catch
- Railway-oriented programming foundation

Key Concepts:
    - Business Errors vs Platform Exceptions: Business logic errors (invalid input,
      not found, etc.) use Result. Platform failures (network, disk) use exceptions.
    - Explicit vs Implicit: Result forces explicit handling at compile time.
      No silent failures or forgotten error checks.
    - Composition: Result supports map/flat_map for functional composition
      (see result_patterns.py).

Run: python -m examples.foundations.result_basics
"""

# ============================================================================
# Imports
# ============================================================================

from examples.foundations._result_basics.operations import divide
from examples.foundations._result_basics.operations import parse_int
from examples.foundations._result_basics.runner import _related_examples
from examples.foundations._result_basics.runner import run_result_basics_demo

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_related_examples',
    'divide',
    'parse_int',
    'run_result_basics_demo',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Result contract basics with comprehensive examples."""
    run_result_basics_demo()


if __name__ == '__main__':
    main()
