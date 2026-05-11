"""Tests for the changed-scope guidance CLI declaration."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.checks.cli.governance.scope.guidance as module
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import (
    collect_changed_scope_guidance_check_result,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import get_check_hint

# ============================================================================
# Tests
# ============================================================================


def test_changed_scope_guidance_cli_declares_current_scoped_check_contract() -> None:
    """The CLI surface is only a declaration around the changed-scope guidance scanner."""
    assert isinstance(module.main, ScopedIssueCheck)
    assert module.main.title == CHECK_TITLE
    assert module.main.hint_provider is get_check_hint
    assert module.main.collect_result is collect_changed_scope_guidance_check_result
