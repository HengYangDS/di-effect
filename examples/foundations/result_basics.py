"""Contracts Layer: Result Contract - Basics.

Demonstrates the Result[E, T] contract for explicit error handling.

Architecture Layer: Contracts (Core Runtime)
Contract: Result[E, T] - business error boundary
Reference: ADR-023, ADR-028

Run: python -m examples.foundations.result_basics
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Basic Result Usage
# ============================================================================


def divide(a: float, b: float) -> Result[str, float]:
    """Divide two numbers, returning Result.

    Returns:
        Success(value) if b != 0
        Failure(error) if b == 0
    """
    if b == 0:
        return Failure(error='Division by zero')
    return Success(value=a / b)


def parse_int(value: str) -> Result[str, int]:
    """Parse string to int, returning Result."""
    try:
        return Success(value=int(value.strip()))
    except ValueError:
        return Failure(error=f'Cannot parse "{value}" as integer')


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Result contract basics."""
    print('=' * 70)
    print('Contracts Layer: Result Contract - Basics')
    print('=' * 70)
    print()
    print('Contract: Result[E, T] separates business errors from exceptions')
    print('Reference: ADR-023 (Result boundaries), ADR-028 (Error taxonomy)')
    print()

    # Example 1: Success case
    print('Example 1: Successful operation')
    result = divide(10, 2)
    print(f'  divide(10, 2): {result}')
    print(f'  is_success: {result.is_success()}')
    if result.is_success():
        print(f'  unwrap: {result.unwrap()}')
    print()

    # Example 2: Failure case
    print('Example 2: Business error (not exception)')
    result = divide(10, 0)
    print(f'  divide(10, 0): {result}')
    print(f'  is_failure: {result.is_failure()}')
    if result.is_failure():
        print(f'  error: {result.error}')
    print()

    # Example 3: Using fold for both branches
    print('Example 3: Explicit handling with fold')

    def format_result(r: Result[str, float]) -> str:
        return r.fold(
            on_failure=lambda err: f'[BUSINESS ERROR] {err}',
            on_success=lambda val: f'[SUCCESS] {val}',
        )

    print(f'  divide(20, 4): {format_result(divide(20, 4))}')
    print(f'  divide(20, 0): {format_result(divide(20, 0))}')
    print()

    # Example 4: Parsing demonstration
    print('Example 4: Parse errors vs exceptions')
    test_cases = ['42', 'abc', '123']
    for test in test_cases:
        result = parse_int(test)
        if result.is_success():
            print(f'  parse("{test}"): [SUCCESS] {result.unwrap()}')
        else:
            print(f'  parse("{test}"): [BUSINESS ERROR] {result.error}')
    print()

    print('=' * 70)
    print('[OK] Result contract demonstrated')
    print('=' * 70)
    print()
    print('Key Contract Points:')
    print('  - Result[E, T] makes errors explicit')
    print('  - Success(value) for successful operations')
    print('  - Failure(error) for business errors')
    print('  - Exceptions reserved for platform failures')
    print('  - .fold() handles both branches explicitly')
    print()
    print('Next: result_patterns.py for map/flat_map composition')
    print('=' * 70)


if __name__ == '__main__':
    main()

# ============================================================================
# Related Examples
# ============================================================================


def _related_examples() -> None:
    """Related examples for learning progression.

    Next: result_patterns.py - Composition patterns (map, flat_map, railway programming)
    Combine with: effect_basics.py - Result + Reader monad = Effect[R,E,T]
    See also: notebooks/quickstart/02_result_patterns.ipynb - Interactive learning
    Pattern: Railway-oriented programming - explicit error channels without exceptions
    """
