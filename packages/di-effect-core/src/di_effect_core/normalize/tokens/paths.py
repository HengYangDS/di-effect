"""Path token normalization helpers.

Responsibility: render path-like values into normalized POSIX-ish tokens.
Usage: import from projection code that accepts pathlib/path-like values.
Boundary: path rendering only; filesystem existence checks stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Public API
# ============================================================================


def path_token(value: object, *, resolve: bool = False) -> str:
    """Return one path-like value as a normalized POSIX-ish string token."""
    if value is None:
        return ""
    if isinstance(value, Path):
        path = value
    elif isinstance(value, os.PathLike):
        path = Path(os.fspath(value))
    else:
        return text_token(value)
    if resolve:
        try:
            path = path.resolve()
        except OSError:
            path = path.absolute()
    return path.as_posix()
