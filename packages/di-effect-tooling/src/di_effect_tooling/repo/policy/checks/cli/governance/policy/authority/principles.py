"""Governance principle check command declarations."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_dispatch_main
from di_effect_tooling.repo.policy.metadata import collect_principle_coverage_issues
from di_effect_tooling.repo.policy.metadata import collect_principle_registry_issues
from di_effect_tooling.repo.policy.metadata import load_principles_payload
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_registry_issues(root: Path) -> Sequence[str]:
    return collect_principle_registry_issues(load_principles_payload(root))


def _collect_coverage_issues(root: Path) -> Sequence[str]:
    return collect_principle_coverage_issues(load_principles_payload(root))


# ============================================================================
# Module State
# ============================================================================

REGISTRY_CHECK = RootIssueCheck(
    'Governance principle registry',
    collect_issues=_collect_registry_issues,
    usage=build_command_plane_tool_text('repo.check.governance.principle-registry'),
    description='Validate tracked governance principle registry metadata.',
)
COVERAGE_CHECK = RootIssueCheck(
    'Governance principle coverage',
    collect_issues=_collect_coverage_issues,
    usage=build_command_plane_tool_text('repo.check.governance.principle-coverage'),
    description='Validate tracked governance principle coverage metadata.',
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_dispatch_main(
    {
        'repo check governance principle-coverage': COVERAGE_CHECK,
        'repo check governance principle-registry': REGISTRY_CHECK,
    }
)
