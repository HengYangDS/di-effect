"""Surface governance tests for `di_effect_governance.runtime.temporal`."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests.unit.di_effect_tooling.repo._surface_governance import (
    assert_docstring_only_package_boundaries,
)
from tests.unit.di_effect_tooling.repo._surface_governance import (
    assert_modules_do_not_declare_export_noise,
)

# ============================================================================
# Tests
# ============================================================================


def test_temporal_governance_package_boundaries_remain_docstring_only() -> None:
    assert_docstring_only_package_boundaries(
        Path('packages/di-effect-governance/src/di_effect_governance/runtime/temporal')
    )


def test_temporal_governance_modules_do_not_declare_export_noise() -> None:
    assert_modules_do_not_declare_export_noise(
        Path('packages/di-effect-governance/src/di_effect_governance/runtime/temporal')
    )
