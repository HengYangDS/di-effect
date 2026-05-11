"""Probe whether one task branch can replay cleanly onto the primary branch.

Responsibility: expose task-branch replay diagnostics as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, summary rendering, and delegation to replay-probe helpers only.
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
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    EXPECTED_PRIMARY_BRANCH_OPTION,
)
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import TASK_BRANCH_ARGUMENT
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_branch.replay_probe import probe_task_branch_replay

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Probe whether one task branch can replay cleanly onto the primary branch.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    source_branch: str = TASK_BRANCH_ARGUMENT,
    expected_primary_branch: Optional[str] = EXPECTED_PRIMARY_BRANCH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Probe one task branch replay without mutating refs or worktrees."""
    return run_local_prepared_command(
        locals(),
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    try:
        result = probe_task_branch_replay(
            current_root,
            source_branch=getattr(args, 'source_branch', ''),
            current_root=current_root,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
        )
    except RuntimeError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line(f'Source task branch: {result.source_branch}')
    emit_line(f'Replay status: {result.status}')
    if result.conflict_paths:
        emit_line('Conflict paths: {}'.format(', '.join(result.conflict_paths)))
    if result.failure_detail:
        emit_line(f'Failure detail: {result.failure_detail}')
    return 0
