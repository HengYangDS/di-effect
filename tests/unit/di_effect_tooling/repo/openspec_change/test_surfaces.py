"""Surface governance tests for `di_effect_tooling.repo.openspec_change`."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests.unit.di_effect_tooling.repo._surface_governance import assert_surface_governance

# ============================================================================
# Tests
# ============================================================================


def test_openspec_change_surface_contract_remains_governed() -> None:
    assert_surface_governance(
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change')
    )
