"""Path-glob selector policy CLI.

Responsibility: expose selector policy validation as one package-owned CLI surface.
Usage: invoke from governance policy orchestration or focused package CLI tests.
Boundary: terminal/report orchestration only; selector scanning lives in package policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.paths.glob_selectors import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.paths.glob_selectors import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.paths.glob_selectors import (
    collect_path_glob_selector_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_path_glob_selector_issues,
    hint=CHECK_HINT,
    usage=build_command_plane_tool_text('repo.check.paths.glob-selectors'),
    description=(
        'Enforce shared repo-relative path-glob selector runtime usage and confine native fnmatch to approved exceptions.'
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
