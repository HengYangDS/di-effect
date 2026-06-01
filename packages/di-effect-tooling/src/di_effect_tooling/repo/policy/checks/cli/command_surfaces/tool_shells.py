"""Validate tool shell surface policy.

Responsibility: expose remaining tool-shell classification as one package-owned policy check.
Usage: invoke via ``di-effect repo check policy tool-shells``.
Boundary: CLI/report orchestration only; inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.tool_shells import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.tool_shells import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.tool_shells import (
    collect_tool_shell_surface_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_USAGE = build_command_plane_tool_text('repo.check.policy.tool-shells')
CHECK_DESCRIPTION = 'Validate package-owned tool-shell surface classification.'
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=CHECK_USAGE,
    help=CHECK_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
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
    """Run the tool-shell surface policy check."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_tool_shell_surface_check(args)


# ============================================================================
# Private Helpers
# ============================================================================

_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_tool_shell_surface_issues,
    hint=CHECK_HINT,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
)


def _run_tool_shell_surface_check(_args: object) -> int:
    return _CHECK.run(usage=CHECK_USAGE)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
