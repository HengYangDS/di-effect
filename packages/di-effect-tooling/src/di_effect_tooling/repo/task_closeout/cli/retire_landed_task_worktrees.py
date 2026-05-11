"""Retire landed active task worktrees through one canonical local-only surface.

Responsibility: expose landed-task retirement as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, summary rendering, and delegation to landed-retirement helpers only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    EXPECTED_PRIMARY_BRANCH_OPTION,
)
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import TASK_BRANCHES_ARGUMENT
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_closeout.landed_retirement import retire_landed_task_worktree

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Retire one or more landed active task worktrees through one local-only flow.',
    add_completion=False,
)

_DELETE_OPTION = typer.Option(
    False,
    '--delete',
    help='Delete retired local task refs after archive + bundle verification succeed.',
)


@app.command()
def run(
    ctx: typer.Context,
    branch_names: List[str] = TASK_BRANCHES_ARGUMENT,
    expected_primary_branch: Optional[str] = EXPECTED_PRIMARY_BRANCH_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Retire one or more landed task worktrees."""
    return run_local_prepared_command(
        locals(),
        overrides={'branch_names': list(branch_names)},
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    results = []
    try:
        for branch_name in getattr(args, 'branch_names', ()):
            results.append(
                retire_landed_task_worktree(
                    current_root,
                    source_branch=branch_name,
                    current_root=current_root,
                    expected_primary_branch=str(
                        getattr(args, 'expected_primary_branch', '') or ''
                    ).strip()
                    or None,
                    delete=bool(getattr(args, 'delete', False)),
                )
            )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    final_status = None
    for result in results:
        final_status = result.retirement_result.archive_result.primary_status
        archive_result = result.retirement_result.archive_result
        emit_line(f'Retired landed task branch: {result.source_entry.branch_name}')
        emit_line(f'Removed worktree: {result.retirement_result.worktree_path.as_posix()}')
        if result.preserved_branch:
            emit_line(f'Preserved local state branch: {result.preserved_branch}')
            emit_line(
                'Preserved worktree: {}'.format(
                    result.preserved_worktree_path.as_posix()
                    if result.preserved_worktree_path is not None
                    else 'missing'
                )
            )
            emit_line(
                f'Transferred scope: {len(result.scope.tracked_paths) if result.scope is not None else 0} tracked path(s), {len(result.scope.untracked_paths) if result.scope is not None else 0} untracked path(s).'
            )
        emit_line(f'Archive root: {archive_result.archive_root.as_posix()}')
        emit_line(f'Archived task refs: {len(archive_result.archived_refs)}')
        if archive_result.archived_refs and all(
            item.deleted for item in archive_result.archived_refs
        ):
            emit_line(
                'Deleted local refs: {}'.format(
                    ', '.join(item.branch_name for item in archive_result.archived_refs)
                )
            )
        else:
            emit_line('Local refs preserved; re-run with --delete to remove them.')
    if final_status is not None:
        emit_line(
            f'Primary checkout remains on {final_status.expected_branch}: {final_status.primary_worktree.path.as_posix()}'
        )
    return 0
