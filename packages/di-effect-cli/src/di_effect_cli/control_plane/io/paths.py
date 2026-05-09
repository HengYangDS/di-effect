"""Control-plane path layout helpers.

Responsibility: Resolve control-plane storage paths and canonical chronicle paths.
Usage: Call get_paths() for path references and ensure_layout() before writes.
Boundary: Only creates layout artifacts when explicitly invoked.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from functools import lru_cache
from pathlib import Path
from typing import Any
from typing import Optional
from typing import cast

from di_effect_tooling.repo.chronicle.paths import CHRONICLE_JSONL_REL
from di_effect_tooling.repo.control_plane.paths import resolve_control_plane_checkout_root
from di_effect_tooling.repo.control_plane.paths import resolve_control_plane_runtime_dir
from di_effect_tooling.repo.control_plane.paths import resolve_control_plane_state_root
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root
from di_effect_tooling.repo.task_execution.store.registry import execution_store_paths

# ============================================================================
# Public API
# ============================================================================


def get_paths() -> RuntimeNamespace:
    """Return control-plane path locations for the current checkout context."""
    root = resolve_control_plane_checkout_root(
        start=Path.cwd(),
        checkout_root_resolver=resolve_repo_root,
        canonical_root_resolver=repo_root,
    )
    override = str(os.environ.get('CONTROL_PLANE_RUNTIME_DIR') or '').strip()
    return _cached_paths(root.as_posix(), override)


def resolve_runtime_paths(paths: Optional[object] = None) -> RuntimeNamespace:
    """Return runtime paths from an optional dynamic paths boundary."""
    if paths is None:
        return get_paths()
    return cast(RuntimeNamespace, paths)


def ensure_layout(*, paths: Optional[RuntimeNamespace] = None) -> None:
    """Ensure the control-plane on-disk layout exists.

    Notes:
        Creates the base directory, leases directory, and canonical chronicle when missing.
    """
    runtime_paths = resolve_runtime_paths(paths)
    runtime_paths.base_dir.mkdir(parents=True, exist_ok=True)
    runtime_paths.leases_dir.mkdir(parents=True, exist_ok=True)
    runtime_paths.handoffs_dir.mkdir(parents=True, exist_ok=True)
    runtime_paths.chronicle_file.parent.mkdir(parents=True, exist_ok=True)
    if not runtime_paths.chronicle_file.exists():
        write_text_path(runtime_paths.chronicle_file, '', encoding='utf-8', newline='\n')


def handoff_markdown_path(task_id: str, *, handoffs_dir: Optional[Path] = None) -> Path:
    """Return the markdown handoff artifact path for one task id."""
    base_dir = handoffs_dir if handoffs_dir is not None else get_paths().handoffs_dir
    return base_dir / '{}.md'.format(str(task_id or '').strip())


def handoff_json_path(task_id: str, *, handoffs_dir: Optional[Path] = None) -> Path:
    """Return the JSON handoff artifact path for one task id."""
    base_dir = handoffs_dir if handoffs_dir is not None else get_paths().handoffs_dir
    return base_dir / '{}.json'.format(str(task_id or '').strip())


def path_ref(path: Path, *, root: Optional[Path] = None) -> str:
    """Return one repo-relative path ref, falling back to the absolute path."""
    effective_root = root if root is not None else get_paths().root
    try:
        return path.relative_to(effective_root).as_posix()
    except ValueError:
        return path.as_posix()


# ============================================================================
# Private Helpers
# ============================================================================


@lru_cache(maxsize=16)
def _cached_paths(root_ref: str, control_plane_dir_override: str) -> RuntimeNamespace:
    """Return cached control-plane paths for one checkout context."""
    root = Path(root_ref)
    state_root = resolve_control_plane_state_root(root, current_root=root)
    if control_plane_dir_override:
        base_dir = Path(control_plane_dir_override)
    else:
        base_dir = resolve_control_plane_runtime_dir(
            root=root,
            current_root=root,
        )
    execution_store = execution_store_paths(root, current_root=root)
    return RuntimeNamespace(
        root=root,
        checkout_root=root,
        state_root=state_root,
        base_dir=base_dir,
        chronicle_file=state_root / CHRONICLE_JSONL_REL,
        executions_file=execution_store.registry_path,
        execution_store=execution_store,
        board_file=base_dir / 'board.md',
        coordination_file=base_dir / 'coordination.json',
        directive_file=base_dir / 'directive.json',
        leases_dir=base_dir / 'leases',
        handoffs_dir=base_dir / 'handoffs',
        lock_file=base_dir / '.lock',
        git_lock_file=base_dir / 'git.lock',
    )


# ============================================================================
# Module State
# ============================================================================

cast(Any, get_paths).cache_clear = _cached_paths.cache_clear
