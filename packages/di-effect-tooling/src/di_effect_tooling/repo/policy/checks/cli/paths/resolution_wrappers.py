"""Validate path-resolution wrapper rules.

Responsibility: expose path-resolution wrapper validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check paths resolution-wrappers``
or focused package CLI tests.
Boundary: CLI/report orchestration only; repository issue collection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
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

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_path_resolution_wrapper_issues,
    hint=CHECK_HINT,
    usage=build_command_plane_tool_text('repo.check.paths.resolution-wrappers'),
    description='Validate path-resolution wrappers against canonical resolver helpers.',
)


main = issue_check_main(lambda: CLI_CHECK)
