"""Control-plane path layout helpers.

Responsibility: Resolve control-plane storage paths and ensure the on-disk layout exists.
Usage: Call get_paths() for path references and ensure_layout() before writes.
Boundary: Only creates layout artifacts when explicitly invoked.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.paths.tools_state import resolve_tools_state_subdir
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.root import resolve_repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ensure_layout',
    'get_paths',
]

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def get_paths() -> SimpleNamespace:
    """Return cached control-plane path locations.

    Returns:
        SimpleNamespace: Namespace with repo root and control-plane storage paths.
    """
    root = _resolve_control_plane_root()
    state_root = _resolve_control_plane_state_root(root)
    base_dir = Path(
        os.environ.get('AGENTS_DIR') or resolve_tools_state_subdir(state_root, 'agents')
    )
    return SimpleNamespace(
        root=root,
        checkout_root=root,
        state_root=state_root,
        base_dir=base_dir,
        events_file=base_dir / 'events.log',
        board_file=base_dir / 'board.md',
        claims_dir=base_dir / 'claims',
        handoffs_dir=base_dir / 'handoffs',
        lock_file=base_dir / '.lock',
        git_lock_file=base_dir / 'git.lock',
    )


def ensure_layout() -> None:
    """Ensure the control-plane on-disk layout exists.

    Notes:
        Creates the base directory, claims directory, and empty event log when missing.
    """
    paths = get_paths()
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    paths.handoffs_dir.mkdir(parents=True, exist_ok=True)
    if not paths.events_file.exists():
        with paths.events_file.open('w', encoding='utf-8', newline='\n') as handle:
            handle.write('')


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_control_plane_root() -> Path:
    """Prefer the current checkout root when commands run inside one checkout.

    Returns:
        Path: Resolved control-plane repository root.
    """
    checkout_root = resolve_repo_root(Path.cwd())
    if _is_control_plane_checkout_root(checkout_root):
        return checkout_root
    return repo_root()


def _resolve_control_plane_state_root(checkout_root: Path) -> Path:
    """Return the shared control-plane state root for one checkout context.

    Args:
        checkout_root (Path): Current checkout root discovered for the running command.

    Returns:
        Path: Shared control-plane state root for the current checkout context.

    Notes:
        Linked git worktrees share control-plane state under the primary checkout so
        claims, events, and heartbeats remain visible across parallel AI chats.
    """
    git_marker = checkout_root / '.git'
    if git_marker.is_dir():
        return checkout_root
    if not git_marker.is_file():
        return checkout_root
    try:
        first_line = git_marker.read_text(encoding='utf-8').splitlines()[0]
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


def _is_control_plane_checkout_root(path: Path) -> bool:
    """Return whether one path looks like a control-plane checkout root.

    Args:
        path (Path): Candidate repository root path.

    Returns:
        bool: True when the path looks like one repo checkout root.
    """
    return (
        path.is_dir()
        and (path / '.git').exists()
        and (path / 'pyproject.toml').is_file()
        and (path / 'packages').is_dir()
        and (path / '.config' / 'tooling' / 'agents').is_dir()
    )
