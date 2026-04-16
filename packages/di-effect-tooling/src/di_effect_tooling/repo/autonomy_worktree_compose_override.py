"""Compose override helpers for linked-worktree Docker gate support.

Responsibility: Generate Docker compose overrides that expose linked-worktree git metadata.
Usage: Import from local Docker gate startup paths before `docker compose up`.
Boundary: Reads repo-local git metadata and writes a small tracked-runtime override file only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_linked_worktree_compose_override',
    'prepare_linked_worktree_compose_override',
]

# ============================================================================
# Types and Constants
# ============================================================================

_GITDIR_PREFIX = 'gitdir:'

# ============================================================================
# Public API
# ============================================================================


def build_linked_worktree_compose_override(root: Path) -> Optional[str]:
    """Build a compose override for linked worktree git metadata.

    Args:
        root (Path): Repository root or worktree checkout root.

    Returns:
        Optional[str]: Override YAML when the checkout is a linked worktree,
            otherwise `None`.
    """
    repo_root = Path(root).resolve()
    git_pointer = _read_git_pointer(repo_root / '.git')
    if git_pointer is None:
        return None
    primary_checkout_root = _resolve_primary_checkout_root(git_pointer)
    if primary_checkout_root is None:
        return None

    mounts = [repo_root.as_posix()]
    mounts.extend(
        path.as_posix() for path in _resolve_primary_checkout_mounts(primary_checkout_root)
    )
    volume_lines = '\n'.join('      - {0}:{0}'.format(path) for path in mounts)
    return (
        'services:\n'
        '  runtime:\n'
        '    volumes:\n'
        '{0}\n'
        '  gate-dev:\n'
        '    volumes:\n'
        '{0}\n'
        '  gate-ci:\n'
        '    volumes:\n'
        '{0}\n'
        '  gate-docs:\n'
        '    volumes:\n'
        '{0}\n'
        '  gate-security:\n'
        '    volumes:\n'
        '{0}\n'
    ).format(volume_lines)


def prepare_linked_worktree_compose_override(root: Path, output_path: Path) -> Optional[Path]:
    """Materialize a linked-worktree compose override when needed.

    Args:
        root (Path): Repository root or worktree checkout root.
        output_path (Path): Override file path to write.

    Returns:
        Optional[Path]: Written file path when a linked-worktree override is
            required, else `None`.
    """
    payload = build_linked_worktree_compose_override(root)
    target = Path(output_path)
    if payload is None:
        if target.exists():
            target.unlink()
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    write_text(target, payload, encoding='utf-8', newline='\n')
    return target


# ============================================================================
# Private Helpers
# ============================================================================


def _read_git_pointer(git_path: Path) -> Optional[Path]:
    if not git_path.is_file():
        return None
    raw = read_text(git_path, encoding='utf-8').strip()
    if not raw.startswith(_GITDIR_PREFIX):
        return None
    pointer = raw[len(_GITDIR_PREFIX) :].strip()
    if not pointer:
        return None
    return Path(pointer).resolve()


def _resolve_primary_checkout_root(git_pointer: Path) -> Optional[Path]:
    common_dir_file = git_pointer / 'commondir'
    if not common_dir_file.is_file():
        return None
    raw = read_text(common_dir_file, encoding='utf-8').strip()
    if not raw:
        return None
    common_git_dir = (git_pointer / raw).resolve()
    if not common_git_dir.is_dir() or common_git_dir.name != '.git':
        return None
    return common_git_dir.parent.resolve()


def _resolve_primary_checkout_mounts(primary_checkout_root: Path) -> Tuple[Path, ...]:
    return (primary_checkout_root,)
