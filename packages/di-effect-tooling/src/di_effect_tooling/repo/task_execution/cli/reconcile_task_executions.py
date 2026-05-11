"""Materialize missing task-execution authority for local task branches.

Responsibility: expose execution-authority reconciliation as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, summary rendering, and delegation to reconciliation helpers only.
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
from di_effect_tooling.repo.task_execution.reconcile import reconcile_task_executions

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Materialize missing task-execution authority for one or more local task branches.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    branch_names: List[str] = TASK_BRANCHES_ARGUMENT,
    expected_primary_branch: Optional[str] = EXPECTED_PRIMARY_BRANCH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Reconcile one or more task-execution projections."""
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
    try:
        result = reconcile_task_executions(
            current_root,
            branch_names=getattr(args, 'branch_names', ()),
            current_root=current_root,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line(f'Materialized task executions: {len(result.reconciled_entries)}')
    for item in result.reconciled_entries:
        emit_line(
            f'Materialized {item.branch_name}: task_id={item.task_id}; execution_id={item.execution_id}; disposition={item.disposition}'
        )
    emit_line(f'Unchanged task branches: {len(result.unchanged_entries)}')
    for item in result.unchanged_entries:
        emit_line(
            'Unchanged {}: execution_id={}; disposition={}'.format(
                item.branch_name,
                item.execution_id or 'missing',
                item.execution_disposition or 'missing',
            )
        )
    if result.blocked_entries:
        emit_line(f'Blocked task branches: {len(result.blocked_entries)}', file=sys.stderr)
        for item in result.blocked_entries:
            emit_line(
                'Blocked {}: classification={}; reason_codes={}'.format(
                    item.branch_name,
                    item.classification,
                    ','.join(item.reason_codes),
                ),
                file=sys.stderr,
            )
        emit_line(
            f'Primary checkout remains on {result.primary_status.expected_branch}: {result.primary_status.primary_worktree.path.as_posix()}'
        )
        return 2
    emit_line(
        f'Primary checkout remains on {result.primary_status.expected_branch}: {result.primary_status.primary_worktree.path.as_posix()}'
    )
    return 0
