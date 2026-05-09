"""Promote preserved local state back into productive task work.

Responsibility: expose preserved-state promotion as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, summary rendering, and delegation to preserved-state helpers only.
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
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import BASE_REF_OPTION
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    EXPECTED_PRIMARY_BRANCH_OPTION,
)
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    TARGET_WORKTREE_PATH_OPTION,
)
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_closeout.preserved_state import promote_preserved_task_worktree

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Promote preserved local state into a productive task branch.',
    add_completion=False,
)

_SOURCE_BRANCH_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH',
    help='Preserved task branch or suffix whose dirty local state should resume productive work.',
)

_BRANCH_OPTION = typer.Option(
    None,
    '--branch',
    help='Target productive task branch or suffix (default: collapsed task identity).',
)

_DELETE_OPTION = typer.Option(
    False,
    '--delete',
    help='Delete the retired preserved source ref after archive + bundle verification succeed.',
)


@app.command()
def run(
    ctx: typer.Context,
    source_branch: str = _SOURCE_BRANCH_ARGUMENT,
    branch: Optional[str] = _BRANCH_OPTION,
    path: Optional[str] = TARGET_WORKTREE_PATH_OPTION,
    base_ref: Optional[str] = BASE_REF_OPTION,
    expected_primary_branch: Optional[str] = EXPECTED_PRIMARY_BRANCH_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Promote one preserved task worktree back into productive task work."""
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
        result = promote_preserved_task_worktree(
            current_root,
            source_branch=getattr(args, 'source_branch', ''),
            current_root=current_root,
            branch_name=getattr(args, 'branch', None),
            target_path=target_path,
            base_ref=str(getattr(args, 'base_ref', '') or '').strip() or None,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            delete=bool(getattr(args, 'delete', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line(f'Preserved source branch: {result.source_branch}')
    emit_line(f'Promoted task branch: {result.task_branch}')
    emit_line(f'Source worktree: {result.source_worktree_path.as_posix()}')
    emit_line(f'Target worktree: {result.worktree_path.as_posix()}')
    emit_line(
        f'Transferred scope: {len(result.scope.tracked_paths)} tracked path(s), {len(result.scope.untracked_paths)} untracked path(s).'
    )
    emit_line('Retired preserved source worktree after promotion.')
    emit_line(
        f'Retirement archive root: {result.retirement_result.archive_result.archive_root.as_posix()}'
    )
    return 0
