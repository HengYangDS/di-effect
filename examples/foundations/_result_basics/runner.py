"""Runner for the result basics example."""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.foundations._result_basics.operations import divide
from examples.foundations._result_basics.operations import parse_int

# ============================================================================
# Public API
# ============================================================================


def run_result_basics_demo() -> None:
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
        - Business Errors -> Result: Division by zero, parse errors, not found
        - Platform Exceptions -> Exceptions: Network errors, disk full, OOM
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
    output = _output()
    output.section('Contracts Layer: Result Contract - Basics')
    output.blank()
    output.info('Contract: Result[E, T] separates business errors from exceptions')
    output.info('Reference: ADR-023 (Result boundaries), ADR-028 (Error taxonomy)')
    output.blank()

    output.section('Example 1: Successful operation', char='-')
    result = divide(10, 2)
    output.kv('divide(10, 2)', result)
    output.kv('is_success', result.is_success())
    output.kv('unwrap', result.unwrap())
    output.blank()

    output.section('Example 2: Business error (not exception)', char='-')
    result = divide(10, 0)
    output.kv('divide(10, 0)', result)
    output.kv('is_failure', result.is_failure())
    output.kv('error', result.error)
    output.blank()

    output.section('Example 3: Safe parsing with Result', char='-')
    good_parse = parse_int('42')
    bad_parse = parse_int('abc')

    output.kv('parse_int("42")', good_parse)
    output.kv('parse_int("abc")', bad_parse)
    output.blank()

    output.section('Example 4: Using fold() for explicit handling', char='-')
    output.info('fold(success_handler, failure_handler)')

    good_result = divide(20, 4)
    good_fold = good_result.fold(
        on_success=lambda value: f'Success! Result = {value}',
        on_failure=lambda error: f'Error: {error}',
    )
    output.kv('divide(20, 4).fold(...)', good_fold)

    bad_result = divide(20, 0)
    bad_fold = bad_result.fold(
        on_success=lambda value: f'Success! Result = {value}',
        on_failure=lambda error: f'Error: {error}',
    )
    output.kv('divide(20, 0).fold(...)', bad_fold)
    output.blank()

    output.section('Example 5: Pattern matching with if/else', char='-')
    result = parse_int('999')
    if result.is_success():
        output.kv('Success branch', result.value)
    else:
        output.kv('Failure branch', result.error)
    output.blank()

    result = parse_int('not-a-number')
    if result.is_success():
        output.kv('Success branch', result.value)
    else:
        output.kv('Failure branch', result.error)
    output.blank()

    output.section('Key Takeaways')
    output.info('1. Result forces explicit error handling')
    output.info('2. No try/catch needed for business errors')
    output.info('3. Success/Failure states are explicit')
    output.info('4. Composable with map/flat_map for pipelines')
    output.info('5. Safe handling with fold() and is_success() checks')
    output.section('End')


# ============================================================================
# Helpers
# ============================================================================


def _related_examples() -> None:
    """Related examples for learning progression.

    Next: result_patterns.py - Composition patterns (map, flat_map, railway programming)
    Combine with: effect_basics.py - Result + Reader monad = Effect[R,E,T]
    See also: examples/notebooks/quickstart/result_patterns.ipynb - Interactive learning
    Pattern: Railway-oriented programming - explicit error channels without exceptions

    Notes:
        Private helper.
    """


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.result_basics')
