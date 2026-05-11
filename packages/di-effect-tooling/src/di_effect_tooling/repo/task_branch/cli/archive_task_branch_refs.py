"""Archive local task-branch refs into preservation bundles.

Responsibility: expose the task-branch archive workflow as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, summary rendering, and delegation to archive helpers only.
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
from di_effect_tooling.cli.runtime_support.config import resolve_cli_path
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import ARCHIVE_ROOT_OPTION
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    EXPECTED_PRIMARY_BRANCH_OPTION,
)
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import TASK_BRANCHES_ARGUMENT
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_branch.archive import archive_task_branch_refs

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Archive local task/* refs into off-repo preservation bundles.',
    add_completion=False,
)

_DELETE_OPTION = typer.Option(
    False,
    '--delete',
    help='Delete local task refs after archive + bundle verification succeed.',
)


@app.command()
def run(
    ctx: typer.Context,
    branch_names: List[str] = TASK_BRANCHES_ARGUMENT,
    archive_root: Optional[str] = ARCHIVE_ROOT_OPTION,
    expected_primary_branch: Optional[str] = EXPECTED_PRIMARY_BRANCH_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Archive one or more local task refs."""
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
    resolved_archive_root = resolve_cli_path(getattr(args, 'archive_root', None))
    try:
        result = archive_task_branch_refs(
            current_root,
            branch_names=getattr(args, 'branch_names', ()),
            current_root=current_root,
            archive_root=resolved_archive_root,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            delete=bool(getattr(args, 'delete', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line(f'Archive root: {result.archive_root.as_posix()}')
    emit_line(f'Archived task refs: {len(result.archived_refs)}')
    for item in result.archived_refs:
        emit_line(f'Archived {item.branch_name}: {item.bundle_path.as_posix()}')
    if result.archived_refs and all(item.deleted for item in result.archived_refs):
        emit_line(
            'Deleted local refs: {}'.format(
                ', '.join(item.branch_name for item in result.archived_refs)
            )
        )
    else:
        emit_line('Local refs preserved; re-run with --delete to remove them.')
    emit_line(
        f'Primary checkout remains on {result.primary_status.expected_branch}: {result.primary_status.primary_worktree.path.as_posix()}'
    )
    return 0
