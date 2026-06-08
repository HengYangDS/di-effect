"""Experiment-lane matrix candidate creation CLI.

Responsibility: expand a bounded design matrix into local task candidate worktrees.
Usage: invoke as ``di-effect repo task-branch experiment-create-matrix``.
Boundary: CLI parsing and summary rendering only; worktree creation delegates to tracked helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.task_lifecycle import BASE_REF_OPTION
from di_effect_tooling.cli.runtime.contracts.task_lifecycle import EXPECTED_PRIMARY_BRANCH_OPTION
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.task_experiment.matrix import create_experiment_matrix_candidates

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Create experiment candidate worktrees from a bounded matrix.',
    add_completion=False,
)

_REPEATED_AXIS = typer.Option(
    ...,
    '--axis',
    help='Matrix axis in name=value-a,value-b form. Repeat for multiple axes.',
)

_MAX_CANDIDATES_OPTION = typer.Option(
    12,
    '--max-candidates',
    help='Maximum expanded matrix candidates to create.',
)


@app.command()
def run(
    ctx: typer.Context,
    experiment_slug: str = typer.Option(
        ...,
        '--experiment-slug',
        help='Experiment slug for the candidate lane.',
    ),
    axes: list[str] = _REPEATED_AXIS,
    max_candidates: int = _MAX_CANDIDATES_OPTION,
    base_ref: str | None = BASE_REF_OPTION,
    expected_primary_branch: str | None = EXPECTED_PRIMARY_BRANCH_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Create experiment candidates from a design matrix."""
    return run_local_prepared_command(
        locals(),
        overrides={'axes': list(axes)},
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    primary_root = resolve_primary_checkout_root(current_root)
    try:
        result = create_experiment_matrix_candidates(
            primary_root,
            experiment_slug=str(getattr(args, 'experiment_slug', '') or ''),
            axes=tuple(getattr(args, 'axes', ()) or ()),
            current_root=current_root,
            base_ref=str(getattr(args, 'base_ref', '') or '').strip() or None,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            max_candidates=int(getattr(args, 'max_candidates', 12)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    created_count = sum(1 for item in result.creations if item.bootstrap.created)
    reused_count = sum(1 for item in result.creations if item.bootstrap.reused_existing)
    emit_line(
        f'Experiment matrix: slug={result.experiment_slug} candidates={len(result.candidates)} '
        f'created={created_count} reused={reused_count} report={result.matrix_path.as_posix()}'
    )
    for creation in result.creations:
        emit_line(f'Candidate branch: {creation.branch_name}')
    return 0
