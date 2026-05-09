"""Temporal runtime lifecycle command.

Responsibility: expose governed Temporal runtime lifecycle operations on the public command plane.
Usage: ``di-effect repo temporal runtime doctor --require-running --require-healthy``.
Boundary: local lifecycle report materialization only; external service managers own real processes.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.autonomy.artifacts.temporal import AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL
from di_effect_tooling.repo.autonomy.artifacts.temporal import AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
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

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Operate the governed Temporal runtime lifecycle.', add_completion=False)


@app.command(help='Record a Temporal runtime start request.')
def start(
    ctx: typer.Context,
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Record a Temporal runtime start request."""
    return run_local_prepared_command(locals(), runner=_run_start)


@app.command(help='Record a Temporal runtime stop request.')
def stop(
    ctx: typer.Context,
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Record a Temporal runtime stop request."""
    return run_local_prepared_command(locals(), runner=_run_stop)


@app.command(help='Record a Temporal runtime restart request.')
def restart(
    ctx: typer.Context,
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Record a Temporal runtime restart request."""
    return run_local_prepared_command(locals(), runner=_run_restart)


@app.command(help='Record Temporal runtime status evidence.')
def status(
    ctx: typer.Context,
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Record Temporal runtime status evidence."""
    return run_local_prepared_command(locals(), runner=_run_status)


@app.command(help='Validate Temporal runtime readiness evidence.')
def doctor(  # noqa: PLR0913 - public readiness surface keeps explicit options
    ctx: typer.Context,
    require_running: bool = typer.Option(False, '--require-running'),
    require_healthy: bool = typer.Option(False, '--require-healthy'),
    probe_workflow_status: bool = typer.Option(False, '--probe-workflow-status'),
    max_runtime_fact_rows: int = typer.Option(500, '--max-runtime-fact-rows', min=0),
    max_timed_out_workflows: int = typer.Option(0, '--max-timed-out-workflows', min=0),
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate Temporal runtime readiness evidence."""
    return run_local_prepared_command(locals(), runner=_run_doctor)


@app.command(help='Record Temporal runtime recovery evidence.')
def recover(
    ctx: typer.Context,
    require_running: bool = typer.Option(False, '--require-running'),
    require_healthy: bool = typer.Option(False, '--require-healthy'),
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Record Temporal runtime recovery evidence."""
    return run_local_prepared_command(locals(), runner=_run_recover)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_start(args: object) -> int:
    return _write_runtime_payload(require_runtime_namespace(args), action='start')


def _run_stop(args: object) -> int:
    return _write_runtime_payload(require_runtime_namespace(args), action='stop')


def _run_restart(args: object) -> int:
    return _write_runtime_payload(require_runtime_namespace(args), action='restart')


def _run_status(args: object) -> int:
    return _write_runtime_payload(require_runtime_namespace(args), action='status')


def _run_doctor(args: object) -> int:
    runtime_args = require_runtime_namespace(args)
    return _write_runtime_payload(
        runtime_args,
        action='doctor',
        require_running=bool(runtime_args.require_running),
        require_healthy=bool(runtime_args.require_healthy),
        probe_workflow_status=bool(runtime_args.probe_workflow_status),
        max_runtime_fact_rows=int(runtime_args.max_runtime_fact_rows),
        max_timed_out_workflows=int(runtime_args.max_timed_out_workflows),
    )


def _run_recover(args: object) -> int:
    runtime_args = require_runtime_namespace(args)
    return _write_runtime_payload(
        runtime_args,
        action='recover',
        require_running=bool(runtime_args.require_running),
        require_healthy=bool(runtime_args.require_healthy),
    )


def _write_runtime_payload(args: RuntimeNamespace, *, action: str, **extra: object) -> int:
    report_path = repo_path(str(args.report_path))
    payload = {
        'command': build_command_plane_tool_text('repo.temporal.runtime'),
        'action': action,
        'status': 'materialized',
        'generated_at': utc_timestamp(),
        **extra,
    }
    write_report(report_path, payload)
    append_event(repo_path(str(args.events_path)), {'event': 'temporal.runtime', **payload})
    emit_line(f'Temporal runtime report: {report_path}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the Temporal runtime CLI."""
    return typer_app_main(app)(argv)


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
