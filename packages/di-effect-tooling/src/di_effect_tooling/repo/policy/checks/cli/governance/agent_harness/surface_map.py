"""Validate the agent harness surface map.

Responsibility: expose agent harness surface-map validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check governance agent-harness``.
Boundary: CLI/report orchestration only; repository inspection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map import (
    CHECK_HINT,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map import (
    CHECK_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map import (
    collect_agent_harness_surface_map_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

main = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_agent_harness_surface_map_issues,
    hint=CHECK_HINT,
    usage=build_command_plane_tool_text('repo.check.governance.agent-harness'),
    description='Validate the machine-readable agent harness surface map.',
)
