"""Control-plane runtime path helpers.

Responsibility: Resolve checkout roots, shared state roots, and repo-local runtime
roots for control-plane state.
Usage: Import from CLI and repo tooling before reading or writing control-plane
runtime artifacts.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Callable
from typing import Optional

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.repo.paths.tools_state import resolve_tools_state_subdir
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.root import resolve_repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'looks_like_control_plane_checkout_root',
    'resolve_control_plane_checkout_root',
    'resolve_primary_checkout_root',
    'resolve_control_plane_state_root',
    'resolve_agents_runtime_dir',
]

# ============================================================================
# Public API
# ============================================================================


def looks_like_control_plane_checkout_root(path: Path) -> bool:
    """Return whether one path looks like one control-plane checkout root."""
    candidate = Path(path)
    return (
        candidate.is_dir()
        and (candidate / '.git').exists()
        and (candidate / 'pyproject.toml').is_file()
        and (candidate / 'packages').is_dir()
        and (candidate / '.config' / 'tooling' / 'agents').is_dir()
    )


def resolve_control_plane_checkout_root(
    start: Optional[Path] = None,
    *,
    checkout_root_resolver: Optional[Callable[[Path], Path]] = None,
    canonical_root_resolver: Optional[Callable[[], Path]] = None,
) -> Path:
    """Resolve the active control-plane checkout root for one command context."""
    start_path = Path(start).expanduser().resolve() if start is not None else Path.cwd().resolve()
    resolved_checkout = Path((checkout_root_resolver or resolve_repo_root)(start_path)).resolve()
    if looks_like_control_plane_checkout_root(resolved_checkout):
        return resolved_checkout
    return Path((canonical_root_resolver or repo_root)()).resolve()


def resolve_control_plane_state_root(
    root: Path,
    *,
    current_root: Optional[Path] = None,
) -> Path:
    """Resolve the shared control-plane state root for one checkout context."""
    checkout_root = _resolve_checkout_context_root(root, current_root=current_root)
    return resolve_primary_checkout_root(checkout_root)


def resolve_primary_checkout_root(checkout_root: Path) -> Path:
    """Return the primary checkout root for one checkout, or the checkout itself."""
    return _resolve_primary_checkout_root(Path(checkout_root).expanduser().resolve())


def resolve_agents_runtime_dir(
    root: Path,
    *,
    current_root: Optional[Path] = None,
) -> Path:
    """Resolve the shared agents runtime directory under the primary checkout."""
    override = str(os.environ.get('AGENTS_DIR') or '').strip()
    if override:
        return Path(override)
    state_root = resolve_control_plane_state_root(root, current_root=current_root)
    return resolve_tools_state_subdir(state_root, 'agents')


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_checkout_context_root(root: Path, *, current_root: Optional[Path] = None) -> Path:
    """Return the checkout root that best represents the current execution context."""
    if current_root is not None:
        current_candidate = Path(current_root).expanduser().resolve()
        if looks_like_control_plane_checkout_root(current_candidate):
            return current_candidate
    return Path(root).expanduser().resolve()


def _resolve_primary_checkout_root(checkout_root: Path) -> Path:
    """Return the primary checkout root for one checkout, or the checkout itself."""
    git_marker = checkout_root / '.git'
    if git_marker.is_dir():
        return checkout_root
    if not git_marker.is_file():
        return checkout_root
    try:
        first_line = read_lines(git_marker, encoding='utf-8')[0]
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
