"""Pathlib compatibility helpers.

Responsibility: Provide pathlib helpers so call sites avoid version-specific APIs.
Usage: Use for relative-path checks and small path mutations that must stay Python 3.6 compatible.
Boundary: Thin pathlib helpers only; no higher-level filesystem policy.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'is_relative_to',
    'relative_to_or_none',
    'unlink_missing_ok',
]

# ============================================================================
# Public API
# ============================================================================


def relative_to_or_none(path: Path, other: Path) -> Optional[Path]:
    """Return ``path.relative_to(other)`` when possible, else ``None``.

    Args:
        path (Path): Value for `path`.
        other (Path): Value for `other`.

    Returns:
        Optional[Path]: Computed result.
    """
    try:
        return path.relative_to(other)
    except ValueError:
        return None


def is_relative_to(path: Path, other: Path) -> bool:
    """Return whether ``path`` is relative to ``other`` on all supported Pythons.

    Args:
        path (Path): Value for `path`.
        other (Path): Value for `other`.

    Returns:
        bool: Computed result.
    """
    return relative_to_or_none(path, other) is not None


def unlink_missing_ok(path: Path) -> None:
    """Remove ``path`` when present and ignore missing files.

    Args:
        path (Path): Value for `path`.
    """
    try:
        path.unlink()
    except FileNotFoundError:
        return
