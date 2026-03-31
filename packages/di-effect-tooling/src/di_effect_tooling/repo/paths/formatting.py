"""Path formatting helpers for tooling.

Responsibility: Normalize and format filesystem paths consistently.
Usage: Call normalize_path/format_path for path arguments.
Boundary: No filesystem mutation or I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.paths import format_path as format_path_source
from di_effect_stdlib.io.paths import normalize_path as normalize_path_source

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'format_path',
    'normalize_path',
]

# ============================================================================
# Public API
# ============================================================================


def normalize_path(path: Path, base: Path) -> Path:
    """Normalize a path relative to a base path.

    Args:
        path (Path): Path to normalize.
        base (Path): Base directory.

    Returns:
        Path: Normalized path.
    """
    return normalize_path_source(path, base)


def format_path(path: Path, root: Path) -> str:
    """Return path relative to root when possible.

    Args:
        path (Path): Path to format.
        root (Path): Repository root.

    Returns:
        str: Formatted path.
    """
    return format_path_source(path, root)
