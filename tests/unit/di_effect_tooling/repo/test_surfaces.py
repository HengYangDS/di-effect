"""Whole-package surface governance tests for `di_effect_tooling.repo`."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests.unit.di_effect_tooling.repo._surface_governance import assert_surface_governance

# ============================================================================
# Test Data
# ============================================================================

_SOURCE_ROOT = Path('packages/di-effect-tooling/src/di_effect_tooling/repo')

# ============================================================================
# Tests
# ============================================================================


def test_repo_surface_contract_remains_governed() -> None:
    assert_surface_governance(_SOURCE_ROOT)
