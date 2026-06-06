"""Experiment-lane candidate creation CLI.

Responsibility: create or reuse one candidate task worktree for a bounded experiment lane.
Usage: invoke as ``di-effect repo task-branch experiment-create-candidate``.
Boundary: CLI parsing and summary rendering only; worktree creation delegates to tracked helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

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
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.task_experiment.operations import create_experiment_candidate

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Create or reuse one experiment candidate task worktree.',
    add_completion=False,
)

_CANDIDATE_ARGUMENT = typer.Argument(
    ...,
    metavar='CANDIDATE',
    help='Experiment candidate name, normalized into task/<slug>/candidate/<candidate>.',
)


@app.command()
def run(
    ctx: typer.Context,
    candidate: str = _CANDIDATE_ARGUMENT,
    experiment_slug: str = typer.Option(
        ...,
        '--experiment-slug',
        help='Experiment slug for the candidate lane.',
    ),
    path: str | None = TARGET_WORKTREE_PATH_OPTION,
    base_ref: str | None = BASE_REF_OPTION,
    expected_primary_branch: str | None = EXPECTED_PRIMARY_BRANCH_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Create one experiment candidate task worktree."""
    return run_local_prepared_command(
        locals(),
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    primary_root = resolve_primary_checkout_root(current_root)
    try:
        result = create_experiment_candidate(
            primary_root,
            experiment_slug=str(getattr(args, 'experiment_slug', '') or ''),
            candidate=str(getattr(args, 'candidate', '') or ''),
            current_root=current_root,
            target_path=resolve_cli_path(getattr(args, 'path', None)),
            base_ref=str(getattr(args, 'base_ref', '') or '').strip() or None,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    action = 'Created' if result.bootstrap.created else 'Reused'
    emit_line(
        f'{action} experiment candidate worktree: {result.bootstrap.worktree_path.as_posix()}'
    )
    emit_line(f'Experiment candidate branch: {result.branch_name}')
    emit_line(
        f'Primary checkout remains on {result.bootstrap.primary_status.expected_branch}: '
        f'{result.bootstrap.primary_status.primary_worktree.path.as_posix()}'
    )
    return 0
