"""Tests for package-owned tool changed-scope target mapping."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.tests.changed.targets.tool import _collect_tool_test_files
from di_effect_tooling.tests.changed.targets.tool import _map_tool_tests
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()

# ============================================================================
# Tests
# ============================================================================


def test_package_owned_workflow_change_selects_orchestration_guard() -> None:
    """Package workflow edits should keep the orchestration projection guard in scope."""
    selected = _collect_tool_test_files(
        ROOT,
        'packages/di-effect-tooling/src/di_effect_tooling/tools/airflow/workflows/quant_daily/dag.py',
    )

    assert (
        ROOT / 'tests/unit/di_effect_tooling/tools/orchestration/test_projection_only.py'
        in selected
    )


def test_package_owned_tool_change_maps_to_tool_namespace_tests() -> None:
    """Package tool edits should fall back to package-mirrored tool tests."""
    selected = _map_tool_tests(
        ROOT,
        'packages/di-effect-tooling/src/di_effect_tooling/tools/data_map/service/app.py',
    )

    assert selected == [ROOT / 'tests/unit/di_effect_tooling/tools/data_map']
