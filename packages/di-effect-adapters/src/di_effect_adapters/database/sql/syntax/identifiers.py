"""SQL identifier helpers.

Responsibility: Validate public SQL identifier inputs.
Usage: Import when a helper accepts table, column, or alias names.
Boundary: No SQL statement assembly or IO.
"""

# ============================================================================
# Imports
# ============================================================================

import re

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Types and Constants
# ============================================================================

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\\.[A-Za-z_][A-Za-z0-9_]*)*$")

# ============================================================================
# Public API
# ============================================================================


def normalize_identifier(value: str, *, field: str = "identifier") -> str:
    """Normalize one SQL identifier."""
    value = normalize_non_empty_str(value, field=field)
    if not _IDENTIFIER_RE.match(value):
        message = f"{field} must be a valid SQL identifier"
        raise ValueError(message)
    return value
