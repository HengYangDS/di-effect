"""Render the agent harness status report.

Responsibility: expose the read-only agent harness status projection on the command plane.
Usage: invoke via ``di-effect repo check governance agent-harness-status``.
Boundary: CLI rendering only; report construction lives in the package-owned surface module.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

from lazy_object_proxy import Proxy

from di_effect_tooling.cli.reporting.output import emit_json_document
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.status_report import (
    REPORT_STATUS_INVALID,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.status_report import (
    build_agent_harness_status_report,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.governance.agent-harness-status')
_EXPLICIT_OPTIONS = {
    'json_output': ('--json',),
}

# ============================================================================
# CLI
# ============================================================================


def _build_app() -> object:
    """Build the Cyclopts app lazily so unit tests can import the runner directly."""
    app = cyclopts.App(
        name=PUBLIC_COMMAND,
        help='Render the read-only agent harness status report.',
        help_formatter='plain',
        version_flags=[],
    )

    @app.default
    def run_command(
        *,
        json_output: Annotated[
            bool,
            cyclopts.Parameter(
                name='--json',
                negative=False,
                help='Emit the status report as one JSON document.',
                show_default=False,
            ),
        ] = False,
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
        """Render the read-only agent harness status report."""
        args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
        return run(args)

    return app


app = Proxy(_build_app)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Render the agent harness status report from prepared args."""
    report = build_agent_harness_status_report(repo_root())
    if bool(getattr(args, 'json_output', False)):
        emit_json_document(report, sort_keys=True)
    else:
        emit_report(_render_human_report(report))
    return 1 if report.get('status') == REPORT_STATUS_INVALID else 0


# ============================================================================
# Private Helpers
# ============================================================================


def _render_human_report(report: dict[str, object]) -> str:
    summary = mapping_or_empty(report.get('summary'))
    residue_counts = mapping_or_empty(summary.get('residue_counts'))
    lines = [
        f'Agent harness status: {report.get("status")}',
        f'Source map: {report.get("source_map_ref")}',
        f'Surfaces: {summary.get("surface_family_count", 0)}',
        f'Residue: {_format_residue_counts(residue_counts)}',
        f'Validation issues: {summary.get("validation_issue_count", 0)}',
    ]
    open_residue = tuple(item for item in report.get('open_residue', ()) if isinstance(item, dict))
    if open_residue:
        lines.append('Open residue:')
        for item in open_residue:
            next_action = str(item.get('next_action') or '').strip()
            owner = str(item.get('owner_surface') or '').strip()
            lines.append(f'- {item.get("id")} [{owner}]: {next_action}')
    issues = string_sequence(report.get('validation_issues'))
    if issues:
        lines.append('Validation detail:')
        lines.extend(f'- {issue}' for issue in issues)
    return '\n'.join(lines)


def _format_residue_counts(residue_counts: dict[str, object]) -> str:
    if not residue_counts:
        return 'none'
    return ', '.join(f'{key}={residue_counts[key]}' for key in sorted(residue_counts))


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
