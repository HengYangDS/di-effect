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

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Result contract basics with comprehensive examples.

    This function shows the complete Result workflow:
    1. Success case: Returning values wrapped in Success
    2. Failure case: Returning errors wrapped in Failure
    3. Explicit handling: Using fold() for both branches
    4. Type safety: Compiler ensures both branches are handled

    Key Learning Points:
        - Result[E, T] is a sum type: Success(value: T) | Failure(error: E)
        - No silent failures: Cannot access .value without checking is_success()
        - No forgotten errors: Type system forces explicit handling
        - Composable: Chainable with map/flat_map (see result_patterns.py)
        - Railway-oriented: Success/Failure flow like railway tracks

    Error Handling Philosophy:
        - Business Errors → Result: Division by zero, parse errors, not found
        - Platform Exceptions → Exceptions: Network errors, disk full, OOM
        - Boundary: Result for expected errors, exceptions for unexpected failures

    Example Output:
        Example 1: Successful operation
          divide(10, 2): Success(value=5.0)
          is_success: True
          unwrap: 5.0

        Example 2: Business error (not exception)
          divide(10, 0): Failure(error='Division by zero')
          is_failure: True
          error: Division by zero
    """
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
        """Format Result for display using fold.

        fold() is the primary way to handle Result:
        - on_success: Function to apply to Success value
        - on_failure: Function to apply to Failure error
        - Both branches MUST be provided (exhaustive handling)

        This eliminates forgotten error checks at compile time.
        """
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
# Basic Result Usage
# ============================================================================


def divide(a: float, b: float) -> Result[str, float]:
    """Divide two numbers with explicit error handling.

    Args:
        a: Dividend (numerator).
        b: Divisor (denominator).

    Returns:
        Result[str, float]: Success(value) if division succeeds,
                           Failure(error) if division by zero.

    Example:
        >>> result = divide(10, 2)
        >>> result.is_success()
        True
        >>> result.unwrap()
        5.0

        >>> result = divide(10, 0)
        >>> result.is_failure()
        True
        >>> result.error
        'Division by zero'

    Note:
        Division by zero is a **business error** (invalid input),
        not a platform exception. Use Result for business logic errors,
        exceptions for platform failures (network, disk, etc.).
    """
    if b == 0:
        return Failure(error='Division by zero')
    return Success(value=a / b)


def parse_int(value: str) -> Result[str, int]:
    """Parse string to integer with explicit error handling.

    Args:
        value: String to parse (whitespace trimmed automatically).

    Returns:
        Result[str, int]: Success(int_value) if parsing succeeds,
                         Failure(error_msg) if parsing fails.

    Example:
        >>> parse_int('42').unwrap()
        42
        >>> parse_int('abc').error
        'Cannot parse "abc" as integer'

    Note:
        Invalid input is a **business error** (user provided bad data),
        not an exception. This enables:
        - Type-safe error handling
        - No try/catch needed
        - Composable with map/flat_map
    """
    try:
        return Success(value=int(value.strip()))
    except ValueError:
        return Failure(error=f'Cannot parse "{value}" as integer')


# ============================================================================
# Related Examples
# ============================================================================


def _related_examples() -> None:
    """Related examples for learning progression.

    Next: result_patterns.py - Composition patterns (map, flat_map, railway programming)
    Combine with: effect_basics.py - Result + Reader monad = Effect[R,E,T]
    See also: examples/notebooks/quickstart/result_patterns.ipynb - Interactive learning
    Pattern: Railway-oriented programming - explicit error channels without exceptions
    """
