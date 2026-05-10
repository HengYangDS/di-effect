"""Validate tool shell surface policy.

Responsibility: expose remaining tool-shell classification as one package-owned policy check.
Usage: invoke via ``di-effect repo check policy tool-shells``.
Boundary: CLI/report orchestration only; inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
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

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_tool_shell_surface_issues,
    hint=CHECK_HINT,
    usage=build_command_plane_tool_text('repo.check.policy.tool-shells'),
    description='Validate package-owned tool-shell surface classification.',
)


main = issue_check_main(lambda: CLI_CHECK)
