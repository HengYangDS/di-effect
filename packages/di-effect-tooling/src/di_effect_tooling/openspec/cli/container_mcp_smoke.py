"""OpenSpec container smoke CLI surface.

Responsibility: expose the canonical container smoke CLI and emit terminal summary output.
Usage: invoke via `di-effect repo openspec check container-mcp-smoke`.
Boundary: CLI/reporting orchestration only; Docker/process runtime stays in sibling runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.openspec.runtime.container import run_container_smoke
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.process.json_report import write_json_report

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REPORT_JSON = OPENSPEC_ARTIFACTS.mcp_smoke.named_report_json('container')
DEFAULT_SERVICE = 'openspec'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run OpenSpec MCP smoke inside the tracked Docker runtime.',
    add_completion=False,
)

REPORT_JSON_OPTION = typer.Option(
    DEFAULT_REPORT_JSON,
    '--report-json',
    help='JSON artifact path for the container smoke report.',
)

SERVICE_OPTION = typer.Option(
    DEFAULT_SERVICE,
    '--service',
    help='Compose service that runs the OpenSpec toolchain.',
)


@app.command('run')
def run_command(
    ctx: typer.Context,
    report_json: str = REPORT_JSON_OPTION,
    service: str = SERVICE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run OpenSpec container MCP smoke."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the OpenSpec container MCP smoke report."""
    root = repo_root()
    report = run_container_smoke(root, service=str(args.service))
    persisted = write_json_report(
        root=root,
        output_json=str(args.report_json),
        payload=report,
        status='pass' if bool(report.get('ok')) else 'blocked',
        exit_code=0 if bool(report.get('ok')) else 1,
        sort_keys=True,
    )
    emit_line(
        'OpenSpec container MCP smoke: status={} json={}'.format(
            'pass' if bool(report.get('ok')) else 'blocked',
            persisted.output_path,
        )
    )
    return int(persisted.exit_code)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
