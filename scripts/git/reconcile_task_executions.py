#!/usr/bin/env python
"""Materialize missing task-execution authority for local task branches.

Responsibility: Run the shared execution-authority repair surface for one or more local task
branches.
Usage: Run via ``python -m scripts.git.reconcile_task_executions <task-branch>...`` from any
linked checkout.
Boundary: Delegates all reconciliation semantics to repo-local execution-repair helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.task_execution_reconcile import reconcile_task_executions

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Materialize missing task-execution authority for one or more local task branches.',
    add_completion=False,
)

_BRANCHES_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH...',
    help='One or more task branch suffixes or full task/* branch names.',
)
_EXPECTED_PRIMARY_BRANCH_OPTION = typer.Option(
    None,
    '--expected-primary-branch',
    help='Override the expected primary integration branch (default: dev).',
)


@app.command()
def run(
    ctx: typer.Context,
    branch_names: List[str] = _BRANCHES_ARGUMENT,
    expected_primary_branch: Optional[str] = _EXPECTED_PRIMARY_BRANCH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Reconcile one or more task-execution projections."""
    args = SimpleNamespace(
        branch_names=list(branch_names),
        expected_primary_branch=expected_primary_branch,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one execution-authority reconciliation cycle."""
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
    emit_line('Materialized task executions: {0}'.format(len(result.reconciled_entries)))
    for item in result.reconciled_entries:
        emit_line(
            'Materialized {0}: task_id={1}; execution_id={2}; disposition={3}'.format(
                item.branch_name,
                item.task_id,
                item.execution_id,
                item.disposition,
            )
        )
    emit_line('Unchanged task branches: {0}'.format(len(result.unchanged_entries)))
    for item in result.unchanged_entries:
        emit_line(
            'Unchanged {0}: execution_id={1}; disposition={2}'.format(
                item.branch_name,
                item.execution_id or 'missing',
                item.execution_disposition or 'missing',
            )
        )
    if result.blocked_entries:
        emit_line('Blocked task branches: {0}'.format(len(result.blocked_entries)), file=sys.stderr)
        for item in result.blocked_entries:
            emit_line(
                'Blocked {0}: classification={1}; reason_codes={2}'.format(
                    item.branch_name,
                    item.classification,
                    ','.join(item.reason_codes),
                ),
                file=sys.stderr,
            )
        emit_line(
            'Primary checkout remains on {0}: {1}'.format(
                result.primary_status.expected_branch,
                result.primary_status.primary_worktree.path.as_posix(),
            )
        )
        return 2
    emit_line(
        'Primary checkout remains on {0}: {1}'.format(
            result.primary_status.expected_branch,
            result.primary_status.primary_worktree.path.as_posix(),
        )
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
