"""Tests for the agent harness governance CLI declaration."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.checks.cli.governance.agent_harness.surface_map as module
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

# ============================================================================
# Tests
# ============================================================================


def test_agent_harness_cli_declares_root_issue_check_contract() -> None:
    assert isinstance(module.main, RootIssueCheck)
    assert module.main.title == CHECK_TITLE
    assert module.main.hint == CHECK_HINT
    assert module.main.collect_issues is collect_agent_harness_surface_map_issues
