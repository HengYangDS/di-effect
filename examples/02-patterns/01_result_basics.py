"""Example 01: Result Type Basics.

Demonstrates explicit error handling with Result[E, T].

Run: python -m examples.02-patterns.01_result_basics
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
    """Divide two numbers, returning Result."""
    if b == 0:
        return Failure(error='Division by zero')
    return Success(value=a / b)


def parse_int(value: str) -> Result[str, int]:
    """Parse string to int, returning Result."""
    try:
        return Success(value=int(value))
    except ValueError:
        return Failure(error=f'Cannot parse "{value}" as integer')


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run the Result basics example."""
    print('=' * 70)
    print('Example 01: Result Type Basics')
    print('=' * 70)
    print()

    # Example 1: Success case
    print('Example 1: Successful division')
    result = divide(10, 2)
    if result.is_success():
        print(f'  [OK] Result: {result.unwrap()}')
    else:
        print(f'  [ERR] Error: {result.error}')
    print()

    # Example 2: Failure case
    print('Example 2: Division by zero')
    result = divide(10, 0)
    if result.is_success():
        print(f'  [OK] Result: {result.unwrap()}')
    else:
        print(f'  [ERR] Error: {result.error}')
    print()

    # Example 3: Using fold
    print('Example 3: Using fold for handling both cases')
    result1 = divide(20, 4)
    result2 = divide(20, 0)

    def handle_result(r: Result[str, float]) -> str:
        return r.fold(
            on_failure=lambda err: f'Error: {err}', on_success=lambda val: f'Success: {val}'
        )

    print(f'  divide(20, 4): {handle_result(result1)}')
    print(f'  divide(20, 0): {handle_result(result2)}')
    print()

    # Example 4: Parsing with Result
    print('Example 4: Parsing strings to integers')
    test_cases = ['42', 'abc', '  ', '123']

    for test in test_cases:
        result = parse_int(test)
        if result.is_success():
            print(f'  "{test}" -> [OK] {result.unwrap()}')
        else:
            print(f'  "{test}" -> [ERR] {result.error}')
    print()

    # Example 5: Transforming with map
    print('Example 5: Transforming success values with map')
    result = divide(10, 2).map(lambda x: x * 2)
    if result.is_success():
        print(f'  divide(10, 2) * 2 = {result.unwrap()}')
    print()

    # Example 6: Map on failure has no effect
    print('Example 6: Map on failure (no-op)')
    result = divide(10, 0).map(lambda x: x * 2)
    if result.is_failure():
        print(f'  divide(10, 0) * 2 = [ERR] {result.error}')
    print()

    print('=' * 70)
    print('[OK] Example completed!')
    print('=' * 70)
    print()
    print('Key Takeaways:')
    print('  - Result[E, T] makes errors explicit in type signatures')
    print('  - Success(value) for successful operations')
    print('  - Failure(error) for failed operations')
    print('  - .is_success()/.is_failure() to check status')
    print('  - .unwrap() to extract success value (raises if failure)')
    print('  - .fold() to handle both cases explicitly')
    print('  - .map() transforms success values (no-op on failure)')
    print('=' * 70)


if __name__ == '__main__':
    main()
