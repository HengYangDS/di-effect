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
from typing import Union

from di_effect_stdlib.io.text import read_lines

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'repo_root',
    'resolve_primary_checkout_root',
    'resolve_repo_root',
]

# ============================================================================
# Public API
# ============================================================================


def repo_root() -> Path:
    """Return the active repository root for the current checkout context.

    Returns:
        Path: Resolved repository root.
    """
    checkout_root = resolve_repo_root(Path.cwd())
    if _is_repo_checkout_root(checkout_root):
        return checkout_root
    return resolve_repo_root(Path(__file__))


def resolve_repo_root(start: Optional[Union[str, Path]] = None) -> Path:
    """Resolve repo root based on pyproject or VCS markers.

    Args:
        start (Optional[Union[str, Path]]): Starting path (file or directory).

    Returns:
        Path: Resolved repository root.
    """
    candidate = Path(start).expanduser().resolve() if start else Path.cwd().resolve()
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


def resolve_primary_checkout_root(start: Optional[Union[str, Path]] = None) -> Path:
    """Resolve the primary checkout root shared by linked worktrees."""
    checkout_root = resolve_repo_root(start)
    return _resolve_primary_checkout_root(checkout_root)


# ============================================================================
# Private Helpers
# ============================================================================


def _is_repo_checkout_root(path: Path) -> bool:
    """Return whether one path looks like a repo checkout root.

    Args:
        path (Path): Candidate repository root path.

    Returns:
        bool: True when the path looks like one checkout root for this repo.
    """
    return (
        path.is_dir()
        and (path / '.git').exists()
        and (path / 'pyproject.toml').is_file()
        and (path / 'packages').is_dir()
        and (path / '.config' / 'tooling').is_dir()
    )


def _resolve_primary_checkout_root(checkout_root: Path) -> Path:
    """Return the primary checkout root for one checkout, or the checkout itself."""
    git_marker = checkout_root / '.git'
    if git_marker.is_dir():
        return checkout_root
    if not git_marker.is_file():
        return checkout_root
    try:
        first_line = read_lines(git_marker)[0]
    except (FileNotFoundError, IndexError, OSError, UnicodeDecodeError):
        return checkout_root
    if not first_line.startswith('gitdir:'):
        return checkout_root
    raw_gitdir = first_line[len('gitdir:') :].strip()
    if not raw_gitdir:
        return checkout_root
    gitdir = Path(raw_gitdir)
    if not gitdir.is_absolute():
        gitdir = (checkout_root / gitdir).resolve()
    if gitdir.parent.name != 'worktrees':
        return checkout_root
    common_git_dir = gitdir.parent.parent
    if common_git_dir.name != '.git':
        return checkout_root
    return common_git_dir.parent.resolve()
