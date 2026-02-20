"""Example 02: Result Composition.

Demonstrates chaining Result operations with map and flat_map.

Run: python -m examples.02-patterns.02_result_composition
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
        return Failure(error=f'Number {n} is not positive')
    return Success(value=n)


def validate_range(n: int, min_val: int, max_val: int) -> Result[str, int]:
    """Validate that number is in range."""
    if n < min_val or n > max_val:
        return Failure(error=f'Number {n} not in range [{min_val}, {max_val}]')
    return Success(value=n)


# ============================================================================
# Main
# ============================================================================


def main() -> None:  # noqa: C901, PLR0915
    """Run the Result composition example."""
    print('=' * 70)
    print('Example 02: Result Composition')
    print('=' * 70)
    print()

    # Example 1: Simple map chain
    print('Example 1: Chaining with map')
    result = parse_int('42').map(lambda x: x * 2).map(lambda x: x + 10)
    print(f'  parse("42") * 2 + 10 = {result.unwrap() if result.is_success() else result.error}')
    print()

    # Example 2: flat_map for operations that return Result
    print('Example 2: Chaining with flat_map')

    # This function chains: parse -> validate_positive -> double
    def process_positive_number(value: str) -> Result[str, int]:
        return parse_int(value).flat_map(validate_positive).map(lambda x: x * 2)

    test_cases = ['42', '-5', 'abc', '10']
    for test in test_cases:
        result = process_positive_number(test)
        status = f'[OK] {result.unwrap()}' if result.is_success() else f'[ERR] {result.error}'
        print(f'  process("{test}"): {status}')
    print()

    # Example 3: Complex chain with multiple validations
    print('Example 3: Complex validation chain')

    def process_age(age_str: str) -> Result[str, int]:
        """Parse and validate age (must be positive and in range 0-150)."""
        return (
            parse_int(age_str)
            .flat_map(validate_positive)
            .flat_map(lambda n: validate_range(n, 1, 150))
        )

    test_ages = ['25', '0', '200', '-10', 'abc']
    for age_str in test_ages:
        result = process_age(age_str)
        if result.is_success():
            print(f'  Age "{age_str}": [OK] Valid age {result.unwrap()}')
        else:
            print(f'  Age "{age_str}": [ERR] {result.error}')
    print()

    # Example 4: Error propagation
    print('Example 4: Early termination on error')
    print('  Chain: parse -> positive -> range -> double -> add 100')

    def long_chain(value: str) -> Result[str, int]:
        return (
            parse_int(value)
            .flat_map(validate_positive)
            .flat_map(lambda n: validate_range(n, 1, 100))
            .map(lambda x: x * 2)
            .map(lambda x: x + 100)
        )

    # This will fail at validate_positive
    result1 = long_chain('-5')
    print(f'  long_chain("-5"): [ERR] {result1.error}')

    # This will fail at validate_range
    result2 = long_chain('150')
    print(f'  long_chain("150"): [ERR] {result2.error}')

    # This will succeed
    result3 = long_chain('50')
    print(f'  long_chain("50"): [OK] {result3.unwrap()}')
    print()

    # Example 5: Mixing map and flat_map
    print('Example 5: Real-world example - processing user input')

    def calculate_discount(price_str: str, discount_str: str) -> Result[str, float]:
        """Calculate final price with discount validation."""
        price_result = parse_int(price_str).flat_map(validate_positive).map(lambda x: float(x))

        discount_result = (
            parse_int(discount_str)
            .flat_map(lambda d: validate_range(d, 0, 100))
            .map(lambda d: d / 100.0)
        )

        # Combine both results
        if price_result.is_failure():
            return Failure(error=f'Invalid price: {price_result.error}')
        if discount_result.is_failure():
            return Failure(error=f'Invalid discount: {discount_result.error}')

        price = price_result.unwrap()
        discount = discount_result.unwrap()
        final_price = price * (1 - discount)

        return Success(value=final_price)

    test_cases_discount = [
        ('100', '20'),  # Valid
        ('-50', '20'),  # Invalid price
        ('100', '150'),  # Invalid discount
        ('abc', '20'),  # Parse error
    ]

    for price, discount in test_cases_discount:
        result = calculate_discount(price, discount)
        if result.is_success():
            print(f'  Price ${price}, discount {discount}%: [OK] Final ${result.unwrap():.2f}')
        else:
            print(f'  Price ${price}, discount {discount}%: [ERR] {result.error}')
    print()

    print('=' * 70)
    print('[OK] Example completed!')
    print('=' * 70)
    print()
    print('Key Takeaways:')
    print('  - .map() transforms success values (T -> U)')
    print('  - .flat_map() chains operations that return Result (T -> Result[E, U])')
    print('  - Errors propagate automatically through the chain')
    print('  - Chain stops at first error (short-circuit evaluation)')
    print('  - Enables railway-oriented programming')
    print('  - Clean alternative to nested if/else or try/except')
    print('=' * 70)


if __name__ == '__main__':
    main()
