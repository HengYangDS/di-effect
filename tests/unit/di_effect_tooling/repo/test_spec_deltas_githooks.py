"""Regression coverage for `.githooks` in spec-delta policy."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_spec.delta.policy as spec_deltas_policy

# ============================================================================
# Tests
# ============================================================================


def test_githooks_is_treated_as_code_governed_surface() -> None:
    assert '.githooks/' in spec_deltas_policy.CODE_PREFIXES


def test_githooks_is_not_ignored_by_spec_delta_policy() -> None:
    assert '.githooks/' not in spec_deltas_policy.IGNORED_PREFIXES
