"""Shared hook environment parsing helpers.

Responsibility: normalize boolean, integer, and float env values for hook entrypoints.
Usage: imported by sibling hook scripts.
Boundary: pure environment parsing only; no subprocess or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import os

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_env_enabled',
    '_env_float',
    '_env_int',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _env_enabled(name: str, *, default: bool = False) -> bool:
    """Return normalized boolean for an environment flag."""
    raw = str(os.environ.get(name, '') or '').strip().lower()
    if not raw:
        return default
    return raw in {'1', 'true', 'yes', 'on'}


def _env_float(name: str, *, default: float, minimum: float = 0.0) -> float:
    """Return normalized float env value."""
    raw = str(os.environ.get(name, '') or '').strip()
    try:
        value = float(raw)
    except ValueError:
        value = float(default)
    return value if value >= minimum else minimum


def _env_int(name: str, *, default: int, minimum: int = 0) -> int:
    """Return normalized integer env value."""
    raw = str(os.environ.get(name, '') or '').strip()
    try:
        value = int(raw)
    except ValueError:
        value = int(default)
    return value if value >= minimum else minimum
