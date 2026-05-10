"""Validate the governed execution boundary.

Responsibility: expose execution-boundary validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check boundaries execution``.
Boundary: CLI/report orchestration only; repository issue collection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.execution.boundary import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.execution.boundary import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.execution.boundary import (
    collect_execution_boundary_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_USAGE = build_command_plane_tool_text('repo.check.boundaries.execution')
CHECK_DESCRIPTION = 'Validate the governed execution boundary for repo workflows.'
CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_execution_boundary_issues,
    hint=CHECK_HINT,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
)


main = issue_check_main(lambda: CLI_CHECK)
