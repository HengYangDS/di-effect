"""Validate format-template schema rules.

Responsibility: expose format-template schema validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check quality format-template-schema`` or
focused package CLI tests.
Boundary: CLI option binding and report emission only; report logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.policy.checks.surfaces.format.template_schema import DEFAULT_OUTPUT_REL
from di_effect_tooling.repo.policy.checks.surfaces.format.template_schema import (
    build_format_template_schema_report,
)
from di_effect_tooling.repo.policy.checks.surfaces.format.template_schema import (
    collect_format_template_schema_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.format.template_schema import (
    render_format_template_schema_output_issue,
)
from di_effect_tooling.repo.policy.checks.surfaces.format.template_schema import (
    render_format_template_schema_success_detail,
)
from di_effect_tooling.repo.policy.checks.surfaces.format.template_schema import (
    render_format_template_schema_summary_rows,
)
from di_effect_tooling.repo.policy.checks.surfaces.format.template_schema import (
    write_format_template_schema_report,
)
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Format template schema'
_CHECK_HINT = 'fix template/schema violations and regenerate the report'
DEFAULT_OUTPUT = repo_root() / DEFAULT_OUTPUT_REL

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate format templates against schema.', add_completion=False)

_OUTPUT_OPTION = typer.Option(DEFAULT_OUTPUT, '--output', help='Output JSON report path.')

_CHECK_OPTION = check_option(help_text='Check without writing output.')


@app.command()
def run(
    ctx: typer.Context,
    output: Path = _OUTPUT_OPTION,
    check: bool = _CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the format-template schema validation."""
    return run_local_prepared_command(locals(), runner=_run_format_template_schema_check)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_format_template_schema_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    try:
        output = Path(cli_args.output)
        report = build_format_template_schema_report(root)
        output_status = write_format_template_schema_report(
            report,
            output,
            check=bool(cli_args.check),
        )
    except (OSError, TypeError, UnicodeDecodeError, ValueError) as exc:
        emit_check_error(CHECK_TITLE, reason=str(exc))
        return 2

    output_label = format_path(output, root)
    issues = collect_format_template_schema_issues(report)
    output_issue = render_format_template_schema_output_issue(output_status, output_label)
    if output_issue is not None:
        issues.insert(0, output_issue)

    return emit_issue_check_outcome(
        CHECK_TITLE,
        rows=render_format_template_schema_summary_rows(
            report,
            output_label=output_label,
            output_status=output_status,
        ),
        issues=issues,
        hint=_CHECK_HINT,
        success_detail=render_format_template_schema_success_detail(
            output_status,
            output_label,
        ),
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
