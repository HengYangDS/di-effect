"""Text formatting helpers.

Responsibility: Normalize or format text with optional dependencies.
Usage: Use for text rendering utilities.
Boundary: No template engines or i18n.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Any
from typing import cast

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available

# ============================================================================
# Dependency Guard
# ============================================================================

_INFLECTION = optional('inflection')
_HUMANIZE = optional('humanize')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'to_snake',
    'to_camel',
    'humanize_number',
]

# ============================================================================
# Public API
# ============================================================================


def to_snake(value: str) -> str:
    """Convert a string to snake_case.

    Args:
        value (str): Value to convert.

    Returns:
        str: Snake_case string.
    """
    if optional_available(_INFLECTION):
        inflection = _INFLECTION.require('to_snake')
        return cast(str, inflection.underscore(value))
    step1 = re.sub(r'(.)([A-Z][a-z]+)', r'\1_\2', value)
    return re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', step1).lower()


def to_camel(value: str, upper_first: bool = True) -> str:
    """Convert a string to camelCase or PascalCase.

    Args:
        value (str): Value to convert.
        upper_first (bool): Whether to capitalize the first token.

    Returns:
        str: CamelCase or camelCase string.
    """
    if optional_available(_INFLECTION):
        inflection = _INFLECTION.require('to_camel')
        return cast(str, inflection.camelize(value, uppercase_first_letter=upper_first))
    parts = [part for part in re.split(r'[\s_]+', value) if part]
    if not parts:
        return value
    first = parts[0].capitalize() if upper_first else parts[0].lower()
    rest = [part.capitalize() for part in parts[1:]]
    return ''.join([first, *rest])


def humanize_number(value: Any) -> str:
    """Format a number using humanize when available.

    Args:
        value (Any): Value to format.

    Returns:
        str: Human-readable number string.
    """
    if optional_available(_HUMANIZE):
        humanize = _HUMANIZE.require('humanize_number')
        return cast(str, humanize.intword(value))
    return str(value)
