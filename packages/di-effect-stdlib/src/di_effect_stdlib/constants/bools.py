"""Boolean-related constants for casting utilities.

Responsibility: Define bool conversion and validation constants so defaults stay consistent.
Usage: Use when validating bool-ish inputs.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from typing_extensions import Final

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'STR_TO_BOOL',
    'VALID_BOOL_INTS',
    'VALID_BOOL_FLOATS',
]

# ============================================================================
# Types and Constants
# ============================================================================

STR_TO_BOOL: Final[Dict[str, bool]] = {
    '1': True,
    'true': True,
    'yes': True,
    'on': True,
    'y': True,
    't': True,
    '0': False,
    'false': False,
    'no': False,
    'off': False,
    'n': False,
    'f': False,
}

VALID_BOOL_INTS: Final[frozenset] = frozenset({0, 1})
VALID_BOOL_FLOATS: Final[frozenset] = frozenset({0.0, 1.0})
