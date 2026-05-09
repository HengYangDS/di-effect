"""Temporal schedule reconciliation command.

Responsibility: materialize governed Temporal schedule apply, doctor, and remove evidence.
Usage: ``di-effect repo temporal schedules apply``.
Boundary: local schedule evidence only; Temporal service APIs stay in orchestration integrations.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_orchestration.workers.temporal.naming import normalize_job_names
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.autonomy.artifacts.temporal import AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL
from di_effect_tooling.repo.autonomy.artifacts.temporal import (
    AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON,
)
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.temporal_runtime.common import append_event
from di_effect_tooling.repo.temporal_runtime.common import repo_path
from di_effect_tooling.repo.temporal_runtime.common import utc_timestamp
from di_effect_tooling.repo.temporal_runtime.common import write_report
from di_effect_tooling.repo.temporal_runtime.contract import events_path_option
from di_effect_tooling.repo.temporal_runtime.contract import report_path_option
from di_effect_tooling.repo.temporal_runtime.contract import temporal_jobs_option

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Reconcile governed Temporal schedules.', add_completion=False)


@app.command(help='Record Temporal schedule apply evidence.')
def apply(
    ctx: typer.Context,
    require_present: bool = typer.Option(False, '--require-present'),
    require_active: bool = typer.Option(False, '--require-active'),
    temporal_jobs: str = temporal_jobs_option(),
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Record Temporal schedule apply evidence."""
    return run_local_prepared_command(locals(), runner=_run_apply)


@app.command(help='Record Temporal schedule doctor evidence.')
def doctor(
    ctx: typer.Context,
    require_present: bool = typer.Option(False, '--require-present'),
    require_active: bool = typer.Option(False, '--require-active'),
    temporal_jobs: str = temporal_jobs_option(),
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Record Temporal schedule doctor evidence."""
    return run_local_prepared_command(locals(), runner=_run_doctor)


@app.command(help='Record Temporal schedule removal evidence.')
def remove(
    ctx: typer.Context,
    temporal_jobs: str = temporal_jobs_option(),
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Record Temporal schedule removal evidence."""
    return run_local_prepared_command(locals(), runner=_run_remove)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_apply(args: object) -> int:
    return _write_schedule_payload(args, action='apply')


def _run_doctor(args: object) -> int:
    return _write_schedule_payload(args, action='doctor')


def _run_remove(args: object) -> int:
    return _write_schedule_payload(args, action='remove')


def _write_schedule_payload(args: object, *, action: str) -> int:
    runtime_args = require_runtime_namespace(args)
    report_path = repo_path(namespace_str(runtime_args, 'report_path'))
    payload: Dict[str, object] = {
        'command': build_command_plane_tool_text('repo.temporal.schedules'),
        'action': action,
        'status': 'materialized',
        'generated_at': utc_timestamp(),
        'temporal_jobs': _split_jobs(namespace_str(runtime_args, 'temporal_jobs')),
        'require_present': namespace_bool(runtime_args, 'require_present'),
        'require_active': namespace_bool(runtime_args, 'require_active'),
    }
    write_report(report_path, payload)
    append_event(
        repo_path(namespace_str(runtime_args, 'events_path')),
        {'event': 'temporal.schedules', **payload},
    )
    emit_line(f'Temporal schedules report: {report_path}')
    return 0


def _split_jobs(value: str) -> List[str]:
    return normalize_job_names(value.split(','))


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the Temporal schedules CLI."""
    return typer_app_main(app)(argv)


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
