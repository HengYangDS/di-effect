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

import functools

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Public API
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
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.result_patterns')


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Result composition."""
    output = _output()
    output.section('Contracts Layer: Result Contract - Composition')
    output.blank()
    output.info('Contract: Railway-oriented programming with map/flat_map')
    output.blank()

    # Example 1: Simple map chain
    output.section('Example 1: Chaining with map (transforms values)', char='-')
    result = parse_int('42').map(lambda x: x * 2).map(lambda x: x + 10)
    output.kv(
        'parse("42") * 2 + 10',
        result.unwrap() if result.is_success() else result.error,
    )
    output.blank()

    # Example 2: flat_map for chaining Result-returning operations
    output.section('Example 2: Chaining with flat_map (for Result-returning ops)', char='-')

    def process_positive(value: str) -> Result[str, int]:
        return parse_int(value).flat_map(validate_positive).map(lambda x: x * 2)

    test_cases = ['42', '-5', 'abc']
    for test in test_cases:
        result = process_positive(test)
        status = f'{result.unwrap()}' if result.is_success() else f'Error: {result.error}'
        output.info('process("{test}"): {status}', test=test, status=status)
    output.blank()

    # Example 3: Complex validation chain
    output.section('Example 3: Multi-step validation', char='-')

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
            output.info('age "{age}": Valid ({value})', age=age_str, value=result.unwrap())
        else:
            output.info('age "{age}": {error}', age=age_str, error=result.error)
    output.blank()

    # Example 4: Error short-circuiting
    output.section('Example 4: Early termination on error', char='-')

    def long_chain(value: str) -> Result[str, int]:
        return (
            parse_int(value)
            .flat_map(validate_positive)
            .flat_map(lambda n: validate_range(n, 1, 100))
            .map(lambda x: x * 2)
            .map(lambda x: x + 100)
        )

    output.info('long_chain("-5"): Error: {error}', error=long_chain('-5').error)
    output.info('long_chain("150"): Error: {error}', error=long_chain('150').error)
    result_success = long_chain('50')
    if result_success.is_success():
        output.info('long_chain("50"): Success: {value}', value=result_success.unwrap())
    else:
        output.info('long_chain("50"): Error: {error}', error=result_success.error)
    output.blank()

    output.section('[OK] Result composition demonstrated')
    output.blank()
    output.section('Key Contract Points')
    output.info('.map() transforms success values (T -> U)')
    output.info('.flat_map() chains Result operations (T -> Result[E, U])')
    output.info('Errors propagate automatically (railway-oriented)')
    output.info('Chain stops at first error (short-circuit)')
    output.blank()
    output.info('Next: injector/registration.py for DI')
    output.section('End')


if __name__ == '__main__':
    main()
