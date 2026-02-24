"""Path helpers for stdlib.

Responsibility: Normalize and format filesystem paths consistently.
Usage: Use normalize_path/format_path for path arguments in scripts and tools.
Boundary: No filesystem mutation or I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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
    """Return absolute path under base when relative.

    Args:
        path (Path): Input path.
        base (Path): Base directory for relative paths.

    Returns:
        Path: Expanded path.
    """
    expanded = path.expanduser()
    if expanded.is_absolute():
        return expanded
    return base / expanded


def format_path(path: Path, root: Path) -> str:
    """Return path relative to root when possible.

    Args:
        path (Path): Path to format.
        root (Path): Root path for relative formatting.

    Returns:
        str: Relative path string when under root; absolute otherwise.
    """
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)
