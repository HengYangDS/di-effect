"""Tests for plan cache core helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.injector.plan_cache.core import normalize_plan_cache_policy

# ============================================================================
# Tests
# ============================================================================


def test_normalize_plan_cache_policy_defaults_and_valid() -> None:
    assert normalize_plan_cache_policy(None) == "valid"
    assert normalize_plan_cache_policy("") == "valid"
    assert normalize_plan_cache_policy("  ") == "valid"
    assert normalize_plan_cache_policy("VALID") == "valid"


def test_normalize_plan_cache_policy_invalid() -> None:
    with pytest.raises(ValueError):
        normalize_plan_cache_policy("unknown")
