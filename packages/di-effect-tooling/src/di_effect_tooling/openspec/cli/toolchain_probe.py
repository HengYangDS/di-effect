"""OpenSpec toolchain probe CLI surface.

Responsibility: expose the canonical toolchain probe CLI and emit terminal summary output.
Usage: invoke via `di-effect repo openspec check toolchain-probe`.
Boundary: CLI/reporting orchestration only; probe execution logic stays in sibling runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

import di_effect_tooling.openspec.runtime.probe as probe
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.process.json_report import write_json_report
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REPORT_JSON = OPENSPEC_ARTIFACTS.toolchain_probe.report_json
DEFAULT_COMMAND_TIMEOUT_SECONDS = probe.DEFAULT_COMMAND_TIMEOUT_SECONDS
PUBLIC_COMMAND = build_command_plane_tool_text('repo.openspec.check.toolchain-probe')
_EXPLICIT_OPTIONS = {
    'continue_on_failure': ('--continue-on-failure', '--fail-fast'),
    'report_json': ('--report-json',),
    'command_timeout_seconds': ('--command-timeout-seconds',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Probe OpenSpec toolchain.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *,
    continue_on_failure: Annotated[
        bool,
        cyclopts.Parameter(
            name='--continue-on-failure',
            negative='--fail-fast',
            help='Continue probe even when one command fails.',
        ),
    ] = True,
    report_json: Annotated[
        str,
        cyclopts.Parameter(
            name='--report-json',
            help='Output JSON report path.',
        ),
    ] = DEFAULT_REPORT_JSON,
    command_timeout_seconds: Annotated[
        int,
        cyclopts.Parameter(
            name='--command-timeout-seconds',
            validator=cyclopts.validators.Number(gte=1),
            help='Per-command timeout for each probe step.',
        ),
    ] = DEFAULT_COMMAND_TIMEOUT_SECONDS,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run toolchain probe and write JSON report."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return run(args)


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

main = cyclopts_app_main(app)
