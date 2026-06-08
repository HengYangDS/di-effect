"""Experiment-lane plan initialization CLI.

Responsibility: write the retained hypothesis, criteria, and rubric plan for one lane.
Usage: invoke as ``di-effect repo task-branch experiment-init``.
Boundary: CLI parsing and summary rendering only; artifact writing delegates to tracked helpers.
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
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.task_experiment.planning import initialize_experiment_lane

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Initialize one experiment lane plan artifact.',
    add_completion=False,
)

_REPEATED_SUCCESS_CRITERION = typer.Option(
    ...,
    '--success-criterion',
    help='Experiment success criterion. Repeat for multiple criteria.',
)

_REPEATED_RUBRIC = typer.Option(
    ...,
    '--rubric',
    help='Evaluation rubric row. Repeat for multiple dimensions.',
)

_REPEATED_CANDIDATE = typer.Option(
    None,
    '--candidate',
    help='Planned candidate name. Repeat for multiple candidates.',
)

_REPEATED_AXIS = typer.Option(
    None,
    '--axis',
    help='Optional matrix axis in name=value-a,value-b form. Repeat for multiple axes.',
)


@app.command()
def run(
    ctx: typer.Context,
    experiment_slug: str = typer.Option(
        ...,
        '--experiment-slug',
        help='Experiment slug for the lane.',
    ),
    hypothesis: str = typer.Option(
        ...,
        '--hypothesis',
        help='Concrete hypothesis that the experiment will test.',
    ),
    success_criteria: list[str] = _REPEATED_SUCCESS_CRITERION,
    evaluation_rubric: list[str] = _REPEATED_RUBRIC,
    candidate_names: list[str] | None = _REPEATED_CANDIDATE,
    single_candidate_justification: str = typer.Option(
        '',
        '--single-candidate-justification',
        help='Required when a lane intentionally has only one candidate.',
    ),
    matrix_axes: list[str] | None = _REPEATED_AXIS,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Initialize one experiment lane."""
    return run_local_prepared_command(
        locals(),
        overrides={
            'success_criteria': list(success_criteria),
            'evaluation_rubric': list(evaluation_rubric),
            'candidate_names': list(candidate_names or []),
            'matrix_axes': list(matrix_axes or []),
        },
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    primary_root = resolve_primary_checkout_root(current_root)
    try:
        result = initialize_experiment_lane(
            primary_root,
            experiment_slug=str(getattr(args, 'experiment_slug', '') or ''),
            hypothesis=str(getattr(args, 'hypothesis', '') or ''),
            success_criteria=tuple(getattr(args, 'success_criteria', ()) or ()),
            evaluation_rubric=tuple(getattr(args, 'evaluation_rubric', ()) or ()),
            candidate_names=tuple(getattr(args, 'candidate_names', ()) or ()),
            single_candidate_justification=str(
                getattr(args, 'single_candidate_justification', '') or ''
            ),
            matrix_axes=tuple(getattr(args, 'matrix_axes', ()) or ()),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line(
        f'Initialized experiment lane: slug={result.experiment_slug} '
        f'plan={result.plan_path.as_posix()}'
    )
    return 0
