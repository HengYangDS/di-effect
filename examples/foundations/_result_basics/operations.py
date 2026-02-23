"""Core Result operations for the result basics example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Public API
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
