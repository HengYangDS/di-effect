"""Experiment-lane retrospective CLI.

Responsibility: write retained JSON and Markdown closure summaries for one experiment lane.
Usage: invoke as ``di-effect repo task-branch experiment-retrospective``.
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
from di_effect_tooling.repo.task_experiment.retrospective import write_experiment_retrospective

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Write an experiment-lane retrospective artifact.',
    add_completion=False,
)

_REPEATED_LESSON = typer.Option(
    None,
    '--lesson',
    help='Retrospective lesson. Repeat for multiple lessons.',
)

_REPEATED_NEXT_STEP = typer.Option(
    None,
    '--next-step',
    help='Follow-up step. Repeat for multiple steps.',
)


@app.command()
def run(
    ctx: typer.Context,
    experiment_slug: str = typer.Option(
        ...,
        '--experiment-slug',
        help='Experiment slug for the lane.',
    ),
    winner_candidate: str = typer.Option(
        ...,
        '--winner-candidate',
        help='Selected winner candidate name.',
    ),
    decision_summary: str = typer.Option(
        ...,
        '--decision-summary',
        help='Short decision summary for the retrospective.',
    ),
    lessons: list[str] | None = _REPEATED_LESSON,
    next_steps: list[str] | None = _REPEATED_NEXT_STEP,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Write one experiment retrospective."""
    return run_local_prepared_command(
        locals(),
        overrides={'lessons': list(lessons or []), 'next_steps': list(next_steps or [])},
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    primary_root = resolve_primary_checkout_root(current_root)
    try:
        result = write_experiment_retrospective(
            primary_root,
            experiment_slug=str(getattr(args, 'experiment_slug', '') or ''),
            winner_candidate=str(getattr(args, 'winner_candidate', '') or ''),
            decision_summary=str(getattr(args, 'decision_summary', '') or ''),
            lessons=tuple(getattr(args, 'lessons', ()) or ()),
            next_steps=tuple(getattr(args, 'next_steps', ()) or ()),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line(
        f'Experiment retrospective: slug={result.experiment_slug} '
        f'json={result.retrospective_json_path.as_posix()} '
        f'markdown={result.retrospective_markdown_path.as_posix()}'
    )
    return 0
