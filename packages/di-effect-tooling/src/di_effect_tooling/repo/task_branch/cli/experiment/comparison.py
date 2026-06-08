"""Experiment-lane comparison CLI.

Responsibility: expose a retained-evidence comparison matrix for one experiment lane.
Usage: invoke as ``di-effect repo task-branch experiment-compare``.
Boundary: CLI parsing, report writing, and summary rendering only.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import cast

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.runtime.process.json_report import write_json_report
from di_effect_tooling.repo.task_branch.experiment.comparison import (
    build_experiment_lane_comparison,
)
from di_effect_tooling.repo.task_branch.experiment.status import experiment_comparison_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import normalize_experiment_slug

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Build a retained-evidence comparison matrix for one experiment lane.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    experiment_slug: str = typer.Option(
        '',
        '--experiment-slug',
        help='Experiment slug; defaults to the current task branch stem.',
    ),
    winner_candidate: str = typer.Option(
        '',
        '--winner-candidate',
        help='Candidate name selected by the human or coordinator; report remains read-only.',
    ),
    output_json_path: str = typer.Option(
        '',
        '--output-json-path',
        help='JSON report path; defaults to var/artifacts/experiments/<slug>/comparison.json.',
    ),
    max_candidates: int = typer.Option(
        -1,
        '--max-candidates',
        help='Maximum candidate rows to include in the matrix; negative keeps all rows.',
    ),
    max_evidence_refs_per_candidate: int = typer.Option(
        12,
        '--max-evidence-refs-per-candidate',
        help='Maximum evidence refs to include per candidate; negative keeps all refs.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Build a read-only experiment-lane comparison matrix."""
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
    payload = build_experiment_lane_comparison(
        primary_root,
        experiment_slug=str(getattr(args, 'experiment_slug', '') or ''),
        winner_candidate=str(getattr(args, 'winner_candidate', '') or ''),
        max_candidates=int(getattr(args, 'max_candidates', -1)),
        max_evidence_refs_per_candidate=int(getattr(args, 'max_evidence_refs_per_candidate', 12)),
    )
    slug = normalize_experiment_slug(str(payload.get('experiment_slug') or 'current'))
    report = write_json_report(
        root=primary_root,
        output_json=str(
            getattr(args, 'output_json_path', '') or experiment_comparison_report_ref(slug)
        ),
        payload=payload,
        status=str(payload.get('overall_status') or 'unknown'),
        exit_code=0,
    )
    summary = _mapping(payload.get('summary'))
    emit_line(
        'Experiment comparison: slug={} status={} candidates={} ready={} policy_gaps={} report={}'.format(
            payload.get('experiment_slug') or slug,
            payload.get('overall_status') or 'unknown',
            _int_token(payload.get('candidate_count')),
            _int_token(summary.get('ready_count')),
            _int_token(summary.get('policy_gap_count')),
            report.output_path,
        )
    )
    return 0


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _int_token(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    if isinstance(value, bytes):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0
