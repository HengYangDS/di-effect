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

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.checks.command_lifecycle import parsed_check_main
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.parsing.arguments import compact_namespace_parser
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
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_path
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Format template schema'
CHECK_USAGE = (
    build_command_plane_tool_text('repo.check.quality.format-template-schema')
    + ' [--output PATH] [--check]'
)
_CHECK_HINT = 'fix template/schema violations and regenerate the report'
DEFAULT_OUTPUT = repo_root() / DEFAULT_OUTPUT_REL

# ============================================================================
# Private Helpers
# ============================================================================


def _path_value(value: object) -> Path:
    return Path(str(value))


def _run_format_template_schema_check(cli_args: object) -> int:
    root = repo_root()
    args = require_runtime_namespace(cli_args)
    try:
        output = namespace_path(args, 'output', DEFAULT_OUTPUT)
        report = build_format_template_schema_report(root)
        output_status = write_format_template_schema_report(
            report,
            output,
            check=namespace_bool(args, 'check'),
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
# Module State
# ============================================================================

main = parsed_check_main(
    CHECK_TITLE,
    usage=CHECK_USAGE,
    description='Validate format templates against schema.',
    parse_args=compact_namespace_parser(
        flag_options={'--check': ('check', True)},
        value_options={'--output': 'output'},
        defaults={'check': False, 'output': DEFAULT_OUTPUT},
        value_converters={'output': _path_value},
    ),
    run_check=_run_format_template_schema_check,
)
