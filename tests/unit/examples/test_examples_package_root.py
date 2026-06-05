"""Tests for repository-owned examples package resolution."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

# ============================================================================
# Test Data
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]

# ============================================================================
# Tests
# ============================================================================


def test_examples_package_resolves_to_repo_root() -> None:
    module = importlib.import_module('examples')

    assert Path(module.__file__).resolve() == REPO_ROOT / 'examples' / '__init__.py'


def test_data_platform_projection_modules_remain_importable() -> None:
    projection_module = importlib.import_module(
        'examples.data_platform.quant._daily_factor_pipeline._projections'
    )
    health_module = importlib.import_module('examples.data_platform._runtime._data_map_health')

    assert hasattr(projection_module, 'build_quant_daily_airflow_projection_bundle')
    assert hasattr(health_module, 'DEFAULT_HOT_PATH_HEALTH')
