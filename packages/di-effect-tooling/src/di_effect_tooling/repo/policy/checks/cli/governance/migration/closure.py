"""Surface-migration closure CLI.

Responsibility: expose governed surface-migration closure validation as one
package-owned CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: terminal/report orchestration only; repository scanning lives in package
policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.governance.migration.closure import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.governance.migration.closure import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.governance.migration.closure import (
    collect_surface_migration_closure_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_surface_migration_closure_issues,
    hint=CHECK_HINT,
    usage=build_command_plane_tool_text('repo.check.governance.surface-migration-closure'),
    description=(
        'Fail closed on governed surface migration drift by requiring package-owned policy check CLIs to be inventoried, governance surface registries to resolve to tracked files, and retired flat/residual surface paths to be removed from git.'
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
