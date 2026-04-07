"""Control-plane runtime path helpers.

Responsibility: Resolve shared repo-local runtime roots for control-plane state.
Usage: Import from repo tooling that persists agent runtime artifacts under var/tools.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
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
) -> Path:
    """Resolve the shared agents runtime directory under the primary checkout."""
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
    )
    primary_root = status.primary_worktree.path.resolve()
    return resolve_tools_state_subdir(primary_root, 'agents')
