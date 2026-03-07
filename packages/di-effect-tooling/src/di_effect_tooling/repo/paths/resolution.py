"""Shared repo path resolution helpers.

Responsibility: Normalize absolute and repo-relative path inputs.
Usage: Import from scripts and tooling modules that accept path CLI options.
Boundary: Path resolution only; no filesystem mutation.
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
    'resolve_optional_repo_path',
    'resolve_repo_path',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_repo_path(root: Path, value: str) -> Path:
    """Resolve a potentially relative path from repository root.

    Args:
        root (Path): Repository root path.
        value (str): Path string (absolute or relative).

    Returns:
        Path: Absolute resolved path.
    """
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def resolve_optional_repo_path(root: Path, value: str) -> Optional[Path]:
    """Resolve optional path text into absolute path.

    Args:
        root (Path): Repository root path.
        value (str): Optional path text.

    Returns:
        Optional[Path]: Resolved path when value is non-empty.
    """
    text = str(value).strip()
    if not text:
        return None
    return resolve_repo_path(root, text)
