"""Terminal architecture contract CLI check.

Responsibility: expose terminal contract validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check governance terminal-contract``.
Boundary: CLI/report orchestration only; contract checks live in the policy surface module.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.repo.policy.checks.surfaces.governance.terminal.contract import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.governance.terminal.contract import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.governance.terminal.contract import (
    collect_terminal_contract_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

main = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_terminal_contract_issues,
    hint=CHECK_HINT,
    usage=build_command_plane_tool_text('repo.check.governance.terminal-contract')
    + ' [--log-json]',
    description='Validate the terminal architecture contract and bounded agent capsule.',
)
