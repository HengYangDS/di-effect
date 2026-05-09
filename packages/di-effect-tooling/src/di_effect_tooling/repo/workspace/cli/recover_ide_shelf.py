"""IDE shelf recovery command.

Responsibility: Bind JetBrains shelf recovery to the public repository workspace command plane.
Usage: Run through ``di-effect repo workspace recover-ide-shelf`` from the checkout with shelf state.
Boundary: CLI parsing and result rendering only; recovery semantics live in ``repo.workspace.ide.shelf``.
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
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.workspace.ide.shelf import recover_ide_shelf

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Recover hidden JetBrains shelf state into explicit task-worktree changes.',
    add_completion=False,
)

_BRANCH_OPTION = typer.Option(
    None,
    '--branch',
    help='Target task branch or suffix (default: timestamped shelf-recovery branch).',
)

_DROP_SOURCE_OPTION = typer.Option(
    False,
    '--drop-source',
    help='Remove the source .idea/shelf tree after recovery succeeds.',
)

_REPAIR_PRIMARY_OPTION = typer.Option(
    False,
    '--repair-primary',
    help='Repair the primary checkout back to dev after --drop-source succeeds.',
)


@app.command()
def run(
    ctx: typer.Context,
    branch: Optional[str] = _BRANCH_OPTION,
    path: Optional[str] = TARGET_WORKTREE_PATH_OPTION,
    base_ref: Optional[str] = BASE_REF_OPTION,
    drop_source: bool = _DROP_SOURCE_OPTION,
    repair_primary: bool = _REPAIR_PRIMARY_OPTION,
    expected_primary_branch: Optional[str] = EXPECTED_PRIMARY_BRANCH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Recover one hidden `.idea/shelf` tree."""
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
        result = recover_ide_shelf(
            current_root,
            current_root=current_root,
            branch_name=getattr(args, 'branch', None),
            target_path=target_path,
            base_ref=str(getattr(args, 'base_ref', '') or '').strip() or None,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            drop_source=bool(getattr(args, 'drop_source', False)),
            repair_primary=bool(getattr(args, 'repair_primary', False)),
        )
    except RuntimeError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line(f'Shelf recovery branch: {result.target_branch}')
    emit_line(f'Source shelf: {result.source_shelf_root.as_posix()}')
    emit_line(f'Target worktree: {result.target_root.as_posix()}')
    emit_line(f'Archive root: {result.archive_root.as_posix()}')
    emit_line(f'Recovered shelf entries: {len(result.entries)}')
    emit_line(f'Applied paths: {len(result.applied_paths)}')
    if result.dropped_source:
        emit_line('Source .idea/shelf tree removed.')
    else:
        emit_line('Source .idea/shelf tree preserved; re-run with --drop-source to clear it.')
    if result.primary_repaired:
        emit_line(f'Primary checkout repaired to {result.source_status.expected_branch}.')
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
