"""Experiment-lane closure audit CLI.

Responsibility: expose policy, evidence, winner, and loser-disposition readiness for one lane.
Usage: invoke as ``di-effect repo task-branch experiment-audit``.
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
from di_effect_tooling.cli.runtime_support.contracts.surface import strict_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.runtime.process.json_report import write_json_report
from di_effect_tooling.repo.task_branch.experiment.audit import build_experiment_lane_audit
from di_effect_tooling.repo.task_branch.experiment.audit import experiment_audit_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import normalize_experiment_slug

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Audit experiment-lane closure readiness.',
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
        help='Selected winner candidate; enables loser disposition checks.',
    ),
    output_json_path: str = typer.Option(
        '',
        '--output-json-path',
        help='JSON audit report path; defaults to var/artifacts/experiments/<slug>/audit.json.',
    ),
    max_candidates: int = typer.Option(
        -1,
        '--max-candidates',
        help='Maximum candidate rows to include in the audit; negative keeps all rows.',
    ),
    strict: bool = strict_option(
        help_text='Return non-zero unless the lane is ready for winner absorption.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Audit one experiment lane for closeout readiness."""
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
    payload = build_experiment_lane_audit(
        primary_root,
        experiment_slug=str(getattr(args, 'experiment_slug', '') or ''),
        winner_candidate=str(getattr(args, 'winner_candidate', '') or ''),
        max_candidates=int(getattr(args, 'max_candidates', -1)),
    )
    slug = normalize_experiment_slug(str(payload.get('experiment_slug') or 'current'))
    report = write_json_report(
        root=primary_root,
        output_json=str(getattr(args, 'output_json_path', '') or experiment_audit_report_ref(slug)),
        payload=payload,
        status=str(payload.get('overall_status') or 'unknown'),
        exit_code=0 if payload.get('overall_status') == 'ready_for_winner_absorption' else 1,
    )
    summary = _mapping(payload.get('summary'))
    emit_line(
        'Experiment audit: slug={} status={} candidates={} remote_gaps={} missing_evidence={} missing_dispositions={} invalid_dispositions={} report={}'.format(
            payload.get('experiment_slug') or slug,
            payload.get('overall_status') or 'unknown',
            _int_token(summary.get('candidate_count')),
            _int_token(summary.get('remote_publication_violation_count')),
            _int_token(summary.get('missing_evidence_count')),
            _int_token(summary.get('missing_disposition_count')),
            _int_token(summary.get('invalid_disposition_count')),
            report.output_path,
        )
    )
    if bool(getattr(args, 'strict', False)) and report.exit_code != 0:
        return report.exit_code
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
