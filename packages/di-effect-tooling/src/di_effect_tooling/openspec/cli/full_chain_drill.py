"""OpenSpec full-chain drill CLI surface.

Responsibility: expose the canonical full-chain drill CLI and emit terminal summary output.
Usage: invoke via `di-effect repo openspec full-chain-drill`.
Boundary: CLI/reporting orchestration only; drill planning and execution stay in sibling runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_tooling.openspec.runtime.drill as drill
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_output
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.process.json_report import write_json_report
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT_JSON = OPENSPEC_ARTIFACTS.full_chain_drill.report_json
DEFAULT_OUTPUT_MARKDOWN = OPENSPEC_ARTIFACTS.full_chain_drill.report_markdown
DEFAULT_TIMEOUT_SECONDS = drill.DEFAULT_TIMEOUT_SECONDS

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run retained OpenSpec full-chain drill.', add_completion=False)

OUTPUT_JSON_OPTION = typer.Option(
    DEFAULT_OUTPUT_JSON,
    '--output-json',
    help='Machine-readable drill report path.',
)

OUTPUT_MARKDOWN_OPTION = typer.Option(
    DEFAULT_OUTPUT_MARKDOWN,
    '--output-markdown',
    help='Markdown drill report path.',
)

TIMEOUT_OPTION = typer.Option(
    DEFAULT_TIMEOUT_SECONDS,
    '--timeout-seconds',
    help='Per-command timeout in seconds.',
    min=1,
)


@app.command('run')
def run_command(
    ctx: typer.Context,
    output_json: str = OUTPUT_JSON_OPTION,
    output_markdown: str = OUTPUT_MARKDOWN_OPTION,
    timeout_seconds: int = TIMEOUT_OPTION,
    continue_on_failure: bool = typer.Option(
        True,
        '--continue-on-failure/--fail-fast',
        help='Continue running steps after one required failure.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the retained OpenSpec full-chain drill."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the retained OpenSpec full-chain drill and write reports."""
    root = repo_root()
    payload = drill.collect_drill_report(
        root,
        output_json=str(args.output_json),
        output_markdown=str(args.output_markdown),
        timeout_seconds=int(args.timeout_seconds),
        continue_on_failure=bool(args.continue_on_failure),
    )
    summary = mapping_or_empty(payload.get('summary'))
    status = str(summary.get('status') or 'blocked')
    required_failures = int_value(summary.get('required_failures'), default=0)
    report = write_json_report(
        root=root,
        output_json=str(args.output_json),
        payload=payload,
        status=status,
        exit_code=0 if status == 'pass' else 1,
        sort_keys=True,
    )
    markdown_path = write_text_output(
        root,
        args.output_markdown,
        drill.render_markdown(payload),
    )
    emit_line(
        f'OpenSpec full-chain drill: status={status} required_failures={required_failures} '
        f'json={report.output_path} markdown={markdown_path}'
    )
    return int(report.exit_code)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
