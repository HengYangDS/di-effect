"""Dagster repository for di-effect data platform demos.

Responsibility: expose the merged Dagster ``Definitions`` of the demo scenarios as ``defs``.
Usage: a Dagster workspace loads this module as a ``python_module`` code location; the repository
root must be on ``sys.path``.
Boundary: projection lookup and merge only; the scenarios and their compilation stay under
``examples/``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_orchestration.platforms.dagster import merge_dagster_definitions

# isort: split
from examples.data_platform.archive._projections import build_archive_dagster_projection_bundles
from examples.data_platform.hot_path._projections import (
    build_hot_path_l1_skeleton_dagster_projection_bundle,
)
from examples.data_platform.quant._daily_factor_pipeline._projections import (
    build_quant_daily_dagster_projection_bundle,
)

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parents[4]
_DATA_MAP_PATH = _REPO_ROOT / "var" / "tools" / "data_map" / "data_map.json"
_QUANT_DAILY_DEFINITIONS = build_quant_daily_dagster_projection_bundle(
    checkpoint_path=Path("snapshot_checkpoint.json"),
    trade_date="2026-01-02",
).projection("definitions")
_HOT_PATH_DEFINITIONS = build_hot_path_l1_skeleton_dagster_projection_bundle(
    data_map_path=_DATA_MAP_PATH
).projection("definitions")
_ARCHIVE_DEFINITIONS = tuple(
    bundle.projection("definitions") for bundle in build_archive_dagster_projection_bundles()
)
defs = merge_dagster_definitions(
    (
        _QUANT_DAILY_DEFINITIONS,
        _HOT_PATH_DEFINITIONS,
        *_ARCHIVE_DEFINITIONS,
    )
)
