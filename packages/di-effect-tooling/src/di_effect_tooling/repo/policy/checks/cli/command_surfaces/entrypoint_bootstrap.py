"""Entrypoint bootstrap CLI.

Responsibility: expose direct-run bootstrap validation as one package-owned CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: terminal/report orchestration only; repository scanning lives in package policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.entrypoint_bootstrap import (
    CHECK_HINT,
)
from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.entrypoint_bootstrap import (
    CHECK_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.entrypoint_bootstrap import (
    collect_entrypoint_bootstrap_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_entrypoint_bootstrap_issues,
    hint=CHECK_HINT,
    usage=build_command_plane_tool_text('repo.check.policy.entrypoint-bootstrap'),
    description=(
        'Reject governed noncanonical direct-run entrypoints that import repo packages before their tracked bootstrap contracts are established.'
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
