"""Control-plane path layout helpers.

Responsibility: Resolve control-plane storage paths and canonical chronicle paths.
Usage: Call get_paths() for path references and ensure_layout() before writes.
Boundary: Only creates layout artifacts when explicitly invoked.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.repo.chronicle_runtime import CHRONICLE_JSONL_REL
from di_effect_tooling.repo.control_plane_runtime import resolve_agents_runtime_dir
from di_effect_tooling.repo.control_plane_runtime import resolve_control_plane_checkout_root
from di_effect_tooling.repo.control_plane_runtime import resolve_control_plane_state_root
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.root import resolve_repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ensure_layout',
    'get_paths',
    'handoff_json_path',
    'handoff_markdown_path',
    'path_ref',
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
    root = resolve_control_plane_checkout_root(
        start=Path.cwd(),
        checkout_root_resolver=resolve_repo_root,
        canonical_root_resolver=repo_root,
    )
    state_root = resolve_control_plane_state_root(root, current_root=root)
    base_dir = resolve_agents_runtime_dir(
        root=root,
        current_root=root,
    )
    return SimpleNamespace(
        root=root,
        checkout_root=root,
        state_root=state_root,
        base_dir=base_dir,
        chronicle_file=state_root / CHRONICLE_JSONL_REL,
        board_file=base_dir / 'board.md',
        claims_dir=base_dir / 'claims',
        handoffs_dir=base_dir / 'handoffs',
        lock_file=base_dir / '.lock',
        git_lock_file=base_dir / 'git.lock',
    )


def ensure_layout() -> None:
    """Ensure the control-plane on-disk layout exists.

    Notes:
        Creates the base directory, claims directory, and canonical chronicle when missing.
    """
    paths = get_paths()
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    paths.handoffs_dir.mkdir(parents=True, exist_ok=True)
    paths.chronicle_file.parent.mkdir(parents=True, exist_ok=True)
    if not paths.chronicle_file.exists():
        write_text(paths.chronicle_file, '', encoding='utf-8', newline='\n')


def handoff_markdown_path(task_id: str, *, handoffs_dir: Optional[Path] = None) -> Path:
    """Return the markdown handoff artifact path for one task id."""
    base_dir = handoffs_dir if handoffs_dir is not None else get_paths().handoffs_dir
    return base_dir / '{0}.md'.format(str(task_id or '').strip())


def handoff_json_path(task_id: str, *, handoffs_dir: Optional[Path] = None) -> Path:
    """Return the JSON handoff artifact path for one task id."""
    base_dir = handoffs_dir if handoffs_dir is not None else get_paths().handoffs_dir
    return base_dir / '{0}.json'.format(str(task_id or '').strip())


def path_ref(path: Path, *, root: Optional[Path] = None) -> str:
    """Return one repo-relative path ref, falling back to the absolute path."""
    effective_root = root if root is not None else get_paths().root
    try:
        return path.relative_to(effective_root).as_posix()
    except ValueError:
        return path.as_posix()
