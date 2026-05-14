"""Retire one task worktree and archive the local task ref.

Responsibility: expose task-worktree retirement as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, summary rendering, and delegation to retirement helpers only.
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
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import ARCHIVE_ROOT_OPTION
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    EXPECTED_PRIMARY_BRANCH_OPTION,
)
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import TASK_BRANCH_ARGUMENT
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_worktree.retirement import retire_task_worktree

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Retire one clean task worktree and archive the backing local task ref.',
    add_completion=False,
)

_DELETE_OPTION = typer.Option(
    False,
    '--delete',
    help='Delete the local task ref after archive + bundle verification succeed.',
)

_PRESERVE_UNLANDED_OPTION = typer.Option(
    False,
    '--preserve-unlanded',
    help='Allow preservation-only cleanup for a clean task branch that is not landed.',
)


@app.command()
def run(
    ctx: typer.Context,
    branch: str = TASK_BRANCH_ARGUMENT,
    archive_root: Optional[str] = ARCHIVE_ROOT_OPTION,
    expected_primary_branch: Optional[str] = EXPECTED_PRIMARY_BRANCH_OPTION,
    preserve_unlanded: bool = _PRESERVE_UNLANDED_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Retire one task worktree."""
    return run_local_prepared_command(
        locals(),
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    resolved_archive_root = resolve_cli_path(getattr(args, 'archive_root', None))
    try:
        result = retire_task_worktree(
            current_root,
            branch_name=getattr(args, 'branch', ''),
            current_root=current_root,
            archive_root=resolved_archive_root,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            preserve_unlanded=bool(getattr(args, 'preserve_unlanded', False)),
            delete=bool(getattr(args, 'delete', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    archive_result = result.archive_result
    emit_line(f'Retired task branch: {result.branch_name}')
    emit_line(f'Removed worktree: {result.worktree_path.as_posix()}')
    emit_line(f'Archive root: {archive_result.archive_root.as_posix()}')
    emit_line(f'Archived task refs: {len(archive_result.archived_refs)}')
    for item in archive_result.archived_refs:
        emit_line(f'Archived {item.branch_name}: {item.bundle_path.as_posix()}')
    if archive_result.archived_refs and all(item.deleted for item in archive_result.archived_refs):
        emit_line(
            'Deleted local refs: {}'.format(
                ', '.join(item.branch_name for item in archive_result.archived_refs)
            )
        )
    else:
        emit_line('Local refs preserved; re-run with --delete to remove them.')
    emit_line(
        f'Primary checkout remains on {archive_result.primary_status.expected_branch}: {archive_result.primary_status.primary_worktree.path.as_posix()}'
    )
    return 0
