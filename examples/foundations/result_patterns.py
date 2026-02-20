"""Contracts Layer: Result Contract - Composition.

Demonstrates Result composition with map and flat_map.

Architecture Layer: Contracts (Core Runtime)
Contract: Railway-oriented programming with Result
Reference: ADR-023

Run: python -m examples.foundations.result_patterns
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Helper Functions
# ============================================================================


def parse_int(value: str) -> Result[str, int]:
    """Parse string to int."""
    try:
        return Success(value=int(value.strip()))
    except ValueError:
        return Failure(error=f'Cannot parse "{value}" as integer')


def validate_positive(n: int) -> Result[str, int]:
    """Validate that number is positive."""
    if n <= 0:
        return Failure(error=f'{n} is not positive')
    return Success(value=n)


def validate_range(n: int, min_val: int, max_val: int) -> Result[str, int]:
    """Validate number is in range."""
    if n < min_val or n > max_val:
        return Failure(error=f'{n} not in range [{min_val}, {max_val}]')
    return Success(value=n)


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Result composition."""
    print('=' * 70)
    print('Contracts Layer: Result Contract - Composition')
    print('=' * 70)
    print()
    print('Contract: Railway-oriented programming with map/flat_map')
    print()

    # Example 1: Simple map chain
    print('Example 1: Chaining with map (transforms values)')
    result = parse_int('42').map(lambda x: x * 2).map(lambda x: x + 10)
    print(f'  parse("42") * 2 + 10 = {result.unwrap() if result.is_success() else result.error}')
    print()

    # Example 2: flat_map for chaining Result-returning operations
    print('Example 2: Chaining with flat_map (for Result-returning ops)')

    def process_positive(value: str) -> Result[str, int]:
        return parse_int(value).flat_map(validate_positive).map(lambda x: x * 2)

    test_cases = ['42', '-5', 'abc']
    for test in test_cases:
        result = process_positive(test)
        status = f'{result.unwrap()}' if result.is_success() else f'Error: {result.error}'
        print(f'  process("{test}"): {status}')
    print()

    # Example 3: Complex validation chain
    print('Example 3: Multi-step validation')

    def process_age(age_str: str) -> Result[str, int]:
        return (
            parse_int(age_str)
            .flat_map(validate_positive)
            .flat_map(lambda n: validate_range(n, 1, 150))
        )

    test_ages = ['25', '0', '200', 'abc']
    for age_str in test_ages:
        result = process_age(age_str)
        if result.is_success():
            print(f'  age "{age_str}": Valid ({result.unwrap()})')
        else:
            print(f'  age "{age_str}": {result.error}')
    print()

    # Example 4: Error short-circuiting
    print('Example 4: Early termination on error')

    def long_chain(value: str) -> Result[str, int]:
        return (
            parse_int(value)
            .flat_map(validate_positive)
            .flat_map(lambda n: validate_range(n, 1, 100))
            .map(lambda x: x * 2)
            .map(lambda x: x + 100)
        )

    print(f'  long_chain("-5"): Error: {long_chain("-5").error}')
    print(f'  long_chain("150"): Error: {long_chain("150").error}')
    result_success = long_chain('50')
    if result_success.is_success():
        print(f'  long_chain("50"): Success: {result_success.unwrap()}')
    else:
        print(f'  long_chain("50"): Error: {result_success.error}')
    print()

    print('=' * 70)
    print('[OK] Result composition demonstrated')
    print('=' * 70)
    print()
    print('Key Contract Points:')
    print('  - .map() transforms success values (T -> U)')
    print('  - .flat_map() chains Result operations (T -> Result[E, U])')
    print('  - Errors propagate automatically (railway-oriented)')
    print('  - Chain stops at first error (short-circuit)')
    print()
    print('Next: injector/registration.py for DI')
    print('=' * 70)


if __name__ == '__main__':
    main()
