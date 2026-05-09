"""Replay one finished task branch through the dedicated local integration worktree.

Responsibility: expose local task-branch integration as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, summary rendering, and delegation to integration helpers only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import resolve_cli_path
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    EXPECTED_PRIMARY_BRANCH_OPTION,
)
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    INTEGRATION_WORKTREE_PATH_OPTION,
)
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import TASK_BRANCH_ARGUMENT
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_branch.integration.workflow import integrate_task_branch

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Replay one finished task branch through the dedicated local integration worktree for offline/local closure.',
    add_completion=False,
)

_PROMOTE_MASTER_OPTION = typer.Option(
    False,
    '--promote-master',
    help='Fast-forward the canonical release branch from the integrated dev result.',
)

_PUSH_OPTION = typer.Option(
    False,
    '--push/--no-push',
    help='Push updated integration/release refs after local integration succeeds. Reserved for guarded automation or break-glass accepted-branch publication.',
)


@app.command()
def run(
    ctx: typer.Context,
    source_branch: str = TASK_BRANCH_ARGUMENT,
    path: Optional[str] = INTEGRATION_WORKTREE_PATH_OPTION,
    expected_primary_branch: Optional[str] = EXPECTED_PRIMARY_BRANCH_OPTION,
    promote_master: bool = _PROMOTE_MASTER_OPTION,
    push: bool = _PUSH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Replay one task branch through the dedicated integration worktree."""
    return run_local_prepared_command(
        locals(),
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    target_path = resolve_cli_path(getattr(args, 'path', None))
    try:
        result = integrate_task_branch(
            current_root,
            source_branch=getattr(args, 'source_branch', ''),
            current_root=current_root,
            target_path=target_path,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            promote_release=bool(getattr(args, 'promote_master', False)),
            push=bool(getattr(args, 'push', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line(f'Integrated task branch: {result.source_branch}')
    emit_line(f'Integration worktree: {result.integration_worktree_path.as_posix()}')
    emit_line(f'Replay commits: {len(result.replayed_commits)}')
    if result.promoted_release_branch:
        emit_line(f'Promoted release branch: {result.promoted_release_branch}')
    if result.pushed_refs:
        emit_line('Pushed refs: {}'.format(', '.join(result.pushed_refs)))
    emit_line(
        f'Primary checkout remains on {result.primary_status.expected_branch}: {result.primary_status.primary_worktree.path.as_posix()}'
    )
    return 0
