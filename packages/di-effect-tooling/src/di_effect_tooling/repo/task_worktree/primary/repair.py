"""Task-worktree primary repair helpers.

Responsibility: prune stale worktree metadata and repair the primary checkout branch.
Usage: import from orchestration code that is allowed to mutate primary-worktree state.
Boundary: mutates Git worktree state only via explicit repair operations.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.env.files import merge_process_env
from di_effect_tooling.repo.task_branch.integration.refs import build_integration_checkout_args

from .status import PrimaryWorktreeStatus
from .status import evaluate_primary_worktree_branch

# ============================================================================
# Types and Constants
# ============================================================================

PRIMARY_WORKTREE_AUTOFIX_ENV = 'DI_EFFECT_PRIMARY_WORKTREE_AUTOFIX_ACTIVE'

# ============================================================================
# Public API
# ============================================================================


def prune_git_worktrees(root: Path) -> None:
    """Prune stale Git worktree metadata for one repository."""
    if not Path(root).is_dir():
        return
    result = run_command(
        ['git', 'worktree', 'prune'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    if command_ok(result):
        return
    detail = command_detail(result)
    if 'not a git repository' in detail.lower():
        return
    message = f'git worktree prune failed: {detail or "unknown"}'
    raise RuntimeError(message)


def repair_primary_worktree_branch(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    expected_branch: Optional[str] = None,
) -> PrimaryWorktreeStatus:
    """Repair the primary worktree back to the expected integration branch."""
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_branch,
    )
    if status.primary_matches_expected:
        return status
    if status.primary_is_dirty:
        message = (
            f'Primary worktree drifted from {status.expected_branch} to '
            f'{status.primary_worktree.branch or "DETACHED"}, but it is dirty. '
            'Auto-repair is blocked to preserve uncommitted changes.'
        )
        raise RuntimeError(message)
    checkout_args = _repair_checkout_args(root, expected_branch=status.expected_branch)
    result = run_command(
        ['git', *checkout_args],
        cwd=status.primary_worktree.path,
        env=merge_process_env({PRIMARY_WORKTREE_AUTOFIX_ENV: '1'}),
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(
        result,
        f'repair primary worktree {status.primary_worktree.path.as_posix()} back to {status.expected_branch}',
        default_detail='unknown',
    )
    repaired = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=status.expected_branch,
    )
    if not repaired.primary_matches_expected:
        message = (
            'Primary worktree repair completed but branch still resolved to '
            f'{repaired.primary_worktree.branch or "DETACHED"}.'
        )
        raise RuntimeError(message)
    return repaired


# ============================================================================
# Private Helpers
# ============================================================================


def _repair_checkout_args(root: Path, *, expected_branch: str) -> list:
    return build_integration_checkout_args(root, branch_name=expected_branch)
