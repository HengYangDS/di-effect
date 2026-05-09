"""OpenSpec toolchain probe CLI surface.

Responsibility: expose the canonical toolchain probe CLI and emit terminal summary output.
Usage: invoke via `di-effect repo openspec check toolchain-probe`.
Boundary: CLI/reporting orchestration only; probe execution logic stays in sibling runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_tooling.openspec.runtime.probe as probe
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.process.json_report import write_json_report
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REPORT_JSON = OPENSPEC_ARTIFACTS.toolchain_probe.report_json
DEFAULT_COMMAND_TIMEOUT_SECONDS = probe.DEFAULT_COMMAND_TIMEOUT_SECONDS

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Probe OpenSpec toolchain.', add_completion=False)

REPORT_JSON_OPTION = typer.Option(
    DEFAULT_REPORT_JSON,
    '--report-json',
    help='Output JSON report path.',
)

COMMAND_TIMEOUT_OPTION = typer.Option(
    DEFAULT_COMMAND_TIMEOUT_SECONDS,
    '--command-timeout-seconds',
    help='Per-command timeout for each probe step.',
    min=1,
)


@app.command('run')
def run_command(
    ctx: typer.Context,
    continue_on_failure: bool = typer.Option(
        True,
        '--continue-on-failure/--fail-fast',
        help='Continue probe even when one command fails.',
    ),
    report_json: str = REPORT_JSON_OPTION,
    command_timeout_seconds: int = COMMAND_TIMEOUT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run toolchain probe and write JSON report."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the OpenSpec toolchain probe and write the canonical JSON report."""
    root = repo_root()
    payload = probe.collect_probe_report(
        root,
        continue_on_failure=bool(args.continue_on_failure),
        command_timeout_seconds=int(args.command_timeout_seconds),
    )
    summary = mapping_or_empty(payload.get('summary'))
    status = str(summary.get('status') or 'blocked')
    required_failures = int_value(summary.get('required_failures'), default=1)
    optional_failures = int_value(summary.get('optional_failures'), default=0)
    report = write_json_report(
        root=root,
        output_json=str(args.report_json),
        payload=payload,
        status=status,
        exit_code=0 if required_failures == 0 else 1,
        sort_keys=True,
    )
    emit_line(
        f'Spec toolchain probe: status={status} required_failures={required_failures} '
        f'optional_failures={optional_failures} report={report.output_path}'
    )
    return int(report.exit_code)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
