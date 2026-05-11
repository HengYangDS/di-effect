"""Boolean token normalization helpers.

Responsibility: normalize permissive projection values into deterministic booleans.
Usage: import from read-model projection code that accepts loose boolean flags.
Boundary: boolean coercion only.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Public API
# ============================================================================


def bool_token(value: object) -> bool:
    """Return one best-effort boolean token from loosely typed projection input."""
    if isinstance(value, bool):
        return value
    token = text_token(value).lower()
    if token in ('', '0', 'false', 'no', 'off'):
        return False
    if token in ('1', 'true', 'yes', 'on'):
        return True
    return bool(value)
