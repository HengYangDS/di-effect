"""Shared linked-worktree upstream hygiene helpers.

Responsibility: inspect and clear accidental upstream bindings for local-only linked worktree branches.
Usage: import from task and integration worktree upstream hygiene modules.
Boundary: upstream inspection and cleanup only; branch planning and worktree orchestration stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Optional

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import require_command_ok

# ============================================================================
# Public API
# ============================================================================


def clear_branch_upstream_if_matches(
    root: Path,
    *,
    branch_name: str,
    expected_branch: str,
    failure_label: str,
    resolve_upstream: Optional[Callable[..., str]] = None,
    command_runner: Callable[..., object] = run_command,
) -> None:
    """Clear one branch upstream when it accidentally targets the integration branch."""
    if resolve_upstream is None:
        upstream = resolve_branch_upstream(
            root,
            branch_name=branch_name,
            command_runner=command_runner,
        )
    else:
        upstream = resolve_upstream(root, branch_name=branch_name)
    if not _upstream_targets_branch(upstream, expected_branch=expected_branch):
        return
    result = command_runner(
        ['git', 'branch', '--unset-upstream', branch_name],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(
        result,
        f'clear {failure_label} for {branch_name}',
    )


def resolve_branch_upstream(
    root: Path,
    *,
    branch_name: str,
    command_runner: Callable[..., object] = run_command,
) -> str:
    """Return the configured upstream for one branch, if present."""
    result = command_runner(
        [
            'git',
            'for-each-ref',
            '--format=%(upstream:short)',
            f'refs/heads/{branch_name}',
        ],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(result, f'inspect upstream for {branch_name}')
    return command_stdout(result).strip()


# ============================================================================
# Private Helpers
# ============================================================================


def _upstream_targets_branch(upstream: str, *, expected_branch: str) -> bool:
    token = str(upstream or '').strip()
    if not token:
        return False
    if token == expected_branch:
        return True
    return token.endswith(f'/{expected_branch}')
