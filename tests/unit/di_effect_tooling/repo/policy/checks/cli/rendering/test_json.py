"""Tests for the JSON-rendering CLI declaration."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.checks.cli.rendering.json as module
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import (
    collect_json_rendering_check_result,
)

# ============================================================================
# Tests
# ============================================================================


def test_json_rendering_cli_declares_current_scoped_check_contract() -> None:
    """The CLI surface is only a declaration around the JSON-rendering scanner."""
    assert isinstance(module.main, ScopedIssueCheck)
    assert module.main.title == CHECK_TITLE
    assert module.main.hint == CHECK_HINT
    assert module.main.collect_result is collect_json_rendering_check_result
