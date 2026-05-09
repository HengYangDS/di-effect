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
    assert isinstance(module.CLI_CHECK, ScopedIssueCheck)
    assert module.CLI_CHECK.title == CHECK_TITLE
    assert module.CLI_CHECK.hint_provider is get_check_hint
    assert module.CLI_CHECK.collect_result is collect_changed_scope_guidance_check_result
