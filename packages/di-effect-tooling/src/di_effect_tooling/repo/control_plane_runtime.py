"""Control-plane runtime path helpers.

Responsibility: Resolve shared repo-local runtime roots for control-plane state.
Usage: Import from repo tooling that persists agent runtime artifacts under var/tools.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Mapping
from typing import Optional

from di_effect_tooling.repo.paths.tools_state import resolve_tools_state_subdir
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_agents_runtime_dir',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_agents_runtime_dir(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Path:
    """Resolve the shared agents runtime directory under the primary checkout.

    Args:
        root (Path): Repository root used to evaluate the primary-worktree binding.
        current_root (Optional[Path]): Current checkout root when evaluating from a linked
            worktree.
        env (Optional[Mapping[str, str]]): Optional environment mapping carrying ``AGENTS_DIR``.

    Returns:
        Path: Resolved shared agents runtime directory rooted under the primary checkout.
    """
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
    )
    primary_root = status.primary_worktree.path.resolve()
    raw_agents_dir = str((env or os.environ).get('AGENTS_DIR') or '').strip()
    if raw_agents_dir:
        agents_dir = Path(raw_agents_dir).expanduser()
        if not agents_dir.is_absolute():
            agents_dir = (primary_root / agents_dir).resolve()
        return agents_dir.resolve()
    return resolve_tools_state_subdir(primary_root, 'agents')
