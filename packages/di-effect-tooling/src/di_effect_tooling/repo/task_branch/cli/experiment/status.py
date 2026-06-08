"""Experiment-lane status CLI.

Responsibility: expose candidate branch, worktree, and evidence status for one experiment lane.
Usage: invoke as ``di-effect repo task-branch experiment-status``.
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
from di_effect_tooling.repo.task_branch.experiment.status import build_experiment_lane_status
from di_effect_tooling.repo.task_branch.experiment.status import experiment_status_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import normalize_experiment_slug

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Build a read-only status report for one experiment lane.',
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
    output_json_path: str = typer.Option(
        '',
        '--output-json-path',
        help='JSON report path; defaults to var/artifacts/experiments/<slug>/status.json.',
    ),
    max_candidates: int = typer.Option(
        80,
        '--max-candidates',
        help='Maximum candidate rows to include in the report; negative keeps all rows.',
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
    """Build a read-only experiment-lane status report."""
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
    payload = build_experiment_lane_status(
        primary_root,
        experiment_slug=str(getattr(args, 'experiment_slug', '') or ''),
        max_candidates=int(getattr(args, 'max_candidates', 80)),
        max_evidence_refs_per_candidate=int(getattr(args, 'max_evidence_refs_per_candidate', 12)),
    )
    slug = normalize_experiment_slug(str(payload.get('experiment_slug') or 'current'))
    report = write_json_report(
        root=primary_root,
        output_json=str(
            getattr(args, 'output_json_path', '') or experiment_status_report_ref(slug)
        ),
        payload=payload,
        status='pass',
        exit_code=0,
    )
    emit_line(
        'Experiment status: slug={} candidates={} ready={} remote_gaps={} statuses={} report={}'.format(
            payload.get('experiment_slug') or slug,
            _int_token(payload.get('candidate_count')),
            _int_token(payload.get('comparison_ready_count')),
            _int_token(payload.get('remote_publication_violation_count')),
            _compact_counts(_mapping(payload.get('candidate_status_counts'))),
            report.output_path,
        )
    )
    return 0


def _compact_counts(value: Mapping[str, object]) -> str:
    if not value:
        return '-'
    return ','.join(f'{key}:{value[key]}' for key in sorted(value))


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
