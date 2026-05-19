"""Shell lexical helpers.

Responsibility: Provide shell quoting helpers for command rendering.
Usage: Import shell_join when rendering command tokens.
Boundary: Pure command rendering only; no subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
from collections.abc import Iterable

# ============================================================================
# Public API
# ============================================================================


def shell_join(parts: Iterable[object]) -> str:
    """Return one shell-escaped command string."""
    return shlex.join(str(part) for part in parts)
