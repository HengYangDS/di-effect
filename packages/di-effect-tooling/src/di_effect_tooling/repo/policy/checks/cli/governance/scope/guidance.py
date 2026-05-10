"""Validate changed-scope command guidance rules.

Responsibility: expose changed-scope guidance validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check governance changed-scope-guidance`` or
focused package CLI tests.
Boundary: CLI declaration only; inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import scoped_issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import (
    collect_changed_scope_guidance_check_result,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import get_check_hint
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK = ScopedIssueCheck(
    title=CHECK_TITLE,
    collect_result=collect_changed_scope_guidance_check_result,
    hint_provider=get_check_hint,
)

# ============================================================================
# Module State
# ============================================================================

main = scoped_issue_check_main(
    CHECK_TITLE,
    lambda: CLI_CHECK,
    usage=build_command_plane_tool_text(
        'repo.check.governance.changed-scope-guidance',
        '[--changed-only]',
        '[--base REF]',
        '[--head REF]',
        '[PATH ...]',
    ),
    description='Check changed-scope command guidance policy.',
)
