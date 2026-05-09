"""Temporal worker command.

Responsibility: materialize governed Temporal worker runtime evidence.
Usage: ``di-effect repo temporal worker --heartbeat-path <path>``.
Boundary: local heartbeat/report evidence only; worker process execution stays in orchestration code.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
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
from di_effect_tooling.repo.autonomy.artifacts.temporal import AUTONOMY_TEMPORAL_WORKER_REPORT_JSON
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
from di_effect_tooling.repo.tool_stack.defaults import TEMPORAL_AUTONOMY_TASK_QUEUE

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Materialize Temporal worker runtime evidence.', add_completion=False)


@app.command(name='run')
def command(
    ctx: typer.Context,
    address: str = typer.Option('localhost:7233', '--address', help='Temporal frontend address.'),
    task_queue: str = typer.Option(
        TEMPORAL_AUTONOMY_TASK_QUEUE, '--task-queue', help='Task queue.'
    ),
    heartbeat_path: str = typer.Option('', '--heartbeat-path', help='Optional heartbeat path.'),
    heartbeat_seconds: int = typer.Option(30, '--heartbeat-seconds', min=1),
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_WORKER_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Materialize Temporal worker runtime evidence."""
    return run_local_prepared_command(locals(), runner=run)


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Write the Temporal worker report and optional heartbeat."""
    runtime_args = require_runtime_namespace(args)
    report_path = repo_path(str(runtime_args.report_path))
    payload: Dict[str, object] = {
        'command': build_command_plane_tool_text('repo.temporal.worker'),
        'status': 'materialized',
        'generated_at': utc_timestamp(),
        'address': str(runtime_args.address),
        'task_queue': str(runtime_args.task_queue),
        'heartbeat_seconds': int(runtime_args.heartbeat_seconds),
    }
    write_report(report_path, payload)
    heartbeat_path = str(runtime_args.heartbeat_path or '').strip()
    if heartbeat_path:
        write_report(repo_path(heartbeat_path), payload)
    append_event(repo_path(str(runtime_args.events_path)), {'event': 'temporal.worker', **payload})
    emit_line(f'Temporal worker report: {report_path}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the Temporal worker CLI."""
    return typer_app_main(app)(argv)


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
