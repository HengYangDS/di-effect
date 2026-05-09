"""Temporal governance-cycle command.

Responsibility: materialize one governed Temporal autonomy-cycle report.
Usage: ``di-effect repo temporal cycle --profile unattended``.
Boundary: local report evidence only; Temporal workflow execution remains in orchestration workers.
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
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.autonomy.artifacts.temporal import AUTONOMY_TEMPORAL_CYCLE_REPORT_JSON
from di_effect_tooling.repo.autonomy.artifacts.temporal import AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.temporal_runtime.common import append_event
from di_effect_tooling.repo.temporal_runtime.common import normalize_token
from di_effect_tooling.repo.temporal_runtime.common import repo_path
from di_effect_tooling.repo.temporal_runtime.common import utc_timestamp
from di_effect_tooling.repo.temporal_runtime.common import write_report
from di_effect_tooling.repo.temporal_runtime.contract import events_path_option
from di_effect_tooling.repo.temporal_runtime.contract import report_path_option

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Materialize one Temporal governance cycle.', add_completion=False)


@app.command(name='run')
def command(
    ctx: typer.Context,
    profile: str = typer.Option('unattended', '--profile', help='Cycle profile token.'),
    dry_run: bool = dry_run_option(help_text='Record a dry-run cycle.'),
    report_path: str = report_path_option(AUTONOMY_TEMPORAL_CYCLE_REPORT_JSON),
    events_path: str = events_path_option(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Materialize one Temporal governance cycle."""
    return run_local_prepared_command(locals(), runner=run)


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Write the Temporal governance-cycle report."""
    runtime_args = require_runtime_namespace(args)
    report_path = repo_path(str(runtime_args.report_path))
    dry_run = bool(runtime_args.dry_run)
    payload: Dict[str, object] = {
        'command': build_command_plane_tool_text('repo.temporal.cycle'),
        'profile': normalize_token(str(runtime_args.profile), default='unattended'),
        'status': 'planned' if dry_run else 'materialized',
        'dry_run': dry_run,
        'generated_at': utc_timestamp(),
    }
    write_report(report_path, payload)
    append_event(repo_path(str(runtime_args.events_path)), {'event': 'temporal.cycle', **payload})
    emit_line(f'Temporal cycle report: {report_path}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the Temporal governance-cycle CLI."""
    return typer_app_main(app)(argv)


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
