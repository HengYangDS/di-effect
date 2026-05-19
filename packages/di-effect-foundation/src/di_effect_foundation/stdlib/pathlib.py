"""Pathlib helpers.

Responsibility: Provide pathlib helpers for common path checks and small path mutations.
Usage: Use for relative-path checks and small path mutations.
Boundary: Thin pathlib helpers only; no higher-level filesystem policy.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Public API
# ============================================================================


def relative_to_or_none(path: Path, other: Path) -> Path | None:
    """Return ``path.relative_to(other)`` when possible, else ``None``."""
    try:
        return path.relative_to(other)
    except ValueError:
        return None


def is_relative_to(path: Path, other: Path) -> bool:
    """Return whether ``path`` is relative to ``other``."""
    return path.is_relative_to(other)


def unlink_missing_ok(path: Path) -> None:
    """Remove ``path`` when present and ignore missing files."""
    path.unlink(missing_ok=True)
