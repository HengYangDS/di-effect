"""Repository root resolution helpers.

Responsibility: Resolve the canonical repo root from a starting path.
Usage: Call repo_root() or resolve_repo_root(start) in tooling.
Boundary: Does not validate repo contents beyond marker presence.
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
    'repo_root',
    'resolve_repo_root',
]

# ============================================================================
# Public API
# ============================================================================


def repo_root() -> Path:
    """Return the repository root from this package location.

    Returns:
        Path: Resolved repository root.
    """
    return resolve_repo_root(Path(__file__))


def resolve_repo_root(start: Optional[Path] = None) -> Path:
    """Resolve repo root based on pyproject or VCS markers.

    Args:
        start (Optional[Path]): Starting path (file or directory).

    Returns:
        Path: Resolved repository root.
    """
    candidate = (start or Path.cwd()).resolve()
    if candidate.is_file():
        candidate = candidate.parent
    parents = (candidate, *candidate.parents)
    for parent in parents:
        if (parent / '.git').exists():
            return parent
    for parent in parents:
        if (parent / 'pyproject.toml').is_file() and (parent / 'packages').is_dir():
            return parent
    for parent in parents:
        if (parent / 'pyproject.toml').is_file():
            return parent
    return candidate
