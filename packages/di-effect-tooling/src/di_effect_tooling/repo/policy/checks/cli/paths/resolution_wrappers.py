"""Validate path-resolution wrapper rules.

Responsibility: expose path-resolution wrapper validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check paths resolution-wrappers``
or focused package CLI tests.
Boundary: CLI/report orchestration only; repository issue collection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.policy.checks.surfaces.paths.resolution_wrappers import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.paths.resolution_wrappers import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.paths.resolution_wrappers import (
    collect_path_resolution_wrapper_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_USAGE = build_command_plane_tool_text('repo.check.paths.resolution-wrappers')
CHECK_DESCRIPTION = 'Validate path-resolution wrappers against canonical resolver helpers.'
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
    """Run the path-resolution wrapper policy check."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_path_resolution_wrapper_check(args)


# ============================================================================
# Private Helpers
# ============================================================================

_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_path_resolution_wrapper_issues,
    hint=CHECK_HINT,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
)


def _run_path_resolution_wrapper_check(_args: object) -> int:
    return _CHECK.run(usage=CHECK_USAGE)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
