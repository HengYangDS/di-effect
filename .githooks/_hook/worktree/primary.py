"""Shared primary-worktree guard runners."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Callable
from typing import Dict
from typing import Tuple

from _hook.repo.surfaces.command_plane import _build_public_tool_command
from _hook.repo.surfaces.runtime import load_repo_pythonpath_module

# ============================================================================
# Types and Constants
# ============================================================================

_PRIMARY_WORKTREE_BRANCH_GUARD_TOOL = 'repo.check.worktree.primary-branch'
_PRIMARY_WORKTREE_MUTATION_GUARD_TOOL = 'repo.check.worktree.primary-mutation'

# ============================================================================
# Private Helpers
# ============================================================================


def _run_primary_worktree_branch_guard(
    repo_root: Path,
    *,
    run_command: Callable[..., Any],
    repair: bool = False,
    tool_id: str = _PRIMARY_WORKTREE_BRANCH_GUARD_TOOL,
) -> int:
    """Run the primary-branch guard or repair flow and return its exit code."""
    return _run_guard(
        tool_id,
        repo_root=repo_root,
        run_command=run_command,
        extra_args=('--repair',) if repair else (),
    )


def _run_primary_worktree_mutation_guard(
    repo_root: Path,
    *,
    run_command: Callable[..., Any],
    tool_id: str = _PRIMARY_WORKTREE_MUTATION_GUARD_TOOL,
) -> int:
    """Run the primary-mutation guard and return its exit code."""
    return _run_guard(
        tool_id,
        repo_root=repo_root,
        run_command=run_command,
    )


def _run_guard(
    tool_id: str,
    *,
    repo_root: Path,
    run_command: Callable[..., Any],
    extra_args: Tuple[str, ...] = (),
) -> int:
    """Run one command-plane guard from a git hook context."""
    command = _build_public_tool_command(tool_id, *extra_args)
    result = run_command(command, cwd=repo_root, env=_repo_python_env(repo_root))
    if isinstance(result, int):
        return int(result)
    return int(result.returncode)


def _repo_python_env(repo_root: Path) -> Dict[str, str]:
    """Return canonical repo Python env for command-plane guard subprocesses."""
    pythonpath_module = load_repo_pythonpath_module()
    return dict(pythonpath_module.apply_pythonpath(root=repo_root, bind_current_python=False))
