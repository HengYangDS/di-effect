"""Shell lexical compatibility helpers.

Responsibility: Provide version-safe shell quoting helpers for supported Python versions.
Usage: Import shell_join here instead of calling newer stdlib shlex.join directly.
Boundary: Pure command rendering only; no subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
from typing import Iterable

# ============================================================================
# Public API
# ============================================================================


def shell_join(parts: Iterable[object]) -> str:
    """Return one shell-escaped command string."""
    return ' '.join(shlex.quote(str(part)) for part in parts)
