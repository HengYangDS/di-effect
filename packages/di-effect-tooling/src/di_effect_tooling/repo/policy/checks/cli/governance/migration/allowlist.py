"""Shared allowlist-runtime adoption CLI.

Responsibility: expose shared allowlist-runtime adoption validation as one package-owned CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: terminal/report orchestration only; repository scanning lives in package policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.governance.migration.allowlist import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.governance.migration.allowlist import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.governance.migration.allowlist import (
    collect_allowlist_runtime_adoption_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_allowlist_runtime_adoption_issues,
    hint=CHECK_HINT,
    usage=build_command_plane_tool_text('repo.check.governance.allowlist-runtime-adoption'),
    description=(
        'Reject path-keyed allowlist policy surfaces that reimplement stale/missing allowlist logic instead of reusing the shared allowlist runtime.'
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
