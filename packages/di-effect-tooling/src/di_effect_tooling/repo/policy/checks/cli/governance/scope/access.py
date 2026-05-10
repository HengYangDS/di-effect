"""Validate changed-scope reader access rules.

Responsibility: expose changed-scope reader access validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check governance changed-scope-access`` or
focused package CLI tests.
Boundary: CLI/report orchestration only; repository issue collection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.access import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.access import (
    collect_changed_scope_access_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.access import get_check_hint
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_changed_scope_access_issues,
    hint_provider=get_check_hint,
    usage=build_command_plane_tool_text('repo.check.governance.changed-scope-access'),
    description=(
        'Reject new direct low-level changed-scope readers outside sanctioned owner surfaces, including raw git diff readers and control-plane scope readers.'
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
