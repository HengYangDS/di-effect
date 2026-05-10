"""Validate control-plane transport access rules.

Responsibility: expose control-plane transport validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check governance control-plane-transport-access`` or
focused package CLI tests.
Boundary: CLI/report orchestration only; repository issue collection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.governance.access.facts import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.governance.access.facts import (
    collect_governance_fact_access_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.access.facts import get_check_hint
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_governance_fact_access_issues,
    hint_provider=get_check_hint,
    usage=build_command_plane_tool_text('repo.check.governance.control-plane-transport-access'),
    description=(
        'Reject direct control-plane transport references, weak activation field literals outside sanctioned owner/projection modules, and retired governance-fact transport tokens repository-wide.'
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
