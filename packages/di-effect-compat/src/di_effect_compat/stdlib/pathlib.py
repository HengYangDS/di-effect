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
# Public API
# ============================================================================


def relative_to_or_none(path: Path, other: Path) -> Optional[Path]:
    """Return ``path.relative_to(other)`` when possible, else ``None``."""
    try:
        return path.relative_to(other)
    except ValueError:
        return None


def is_relative_to(path: Path, other: Path) -> bool:
    """Return whether ``path`` is relative to ``other`` on all supported Pythons."""
    return relative_to_or_none(path, other) is not None


def unlink_missing_ok(path: Path) -> None:
    """Remove ``path`` when present and ignore missing files."""
    try:
        path.unlink()
    except FileNotFoundError:
        return
