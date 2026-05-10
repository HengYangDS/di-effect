"""Tooling core-authority CLI.

Responsibility: expose runtime-heavy tooling core-authority validation as one package-owned CLI
surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: terminal/report orchestration only; repository scanning lives in package policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority.tooling_core import (
    CHECK_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority.tooling_core import (
    collect_tooling_core_authority_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority.tooling_core import (
    get_check_hint,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_tooling_core_authority_issues,
    hint_provider=get_check_hint,
    usage=build_command_plane_tool_text('repo.check.governance.tooling-core-authority'),
    description=(
        'Govern runtime-heavy tooling authority lanes so every lane is explicitly declared as migration inventory or as a converged di-effect-core consumer.'
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
