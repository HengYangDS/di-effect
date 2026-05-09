"""Tests for diff-validation rollout command helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.autonomy.rollout.validation.scope as scope_module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_run_changed_tests_enabled_reads_canonical_field() -> None:
    args = TestNamespace(run_changed_tests=False)

    assert scope_module.run_changed_tests_enabled(args) is False
