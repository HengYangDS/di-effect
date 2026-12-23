"""Dagster repository for di-effect data platform demos.

Responsibility: expose the merged Dagster ``Definitions`` of the demo scenarios as ``defs``.
Usage: a Dagster workspace loads this module as a ``python_module`` code location without naming an
attribute; the repository root must be on ``sys.path``. Dagster takes the one ``Definitions`` object
bound at module scope, so the projections are merged inside a function and only ``defs`` is bound.
Boundary: projection lookup and merge only; the scenarios and their compilation stay under
``examples/``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_orchestration.platforms.dagster import merge_dagster_definitions

# isort: split
from examples.data_platform.archive._projections import build_archive_dagster_projection_bundle
from examples.data_platform.compare._projections import build_compare_dagster_projection_bundle
from examples.data_platform.hot_path._projections import (
    build_hot_path_l1_skeleton_dagster_projection_bundle,
)
from examples.data_platform.lakehouse._projections import (
    build_lake_export_dagster_projection_bundle,
)
from examples.data_platform.quant._daily_factor_pipeline._projections import (
    build_quant_daily_dagster_projection_bundle,
)
from examples.data_platform.research._projections import build_research_dagster_projection_bundle

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parents[4]
_DATA_MAP_PATH = (
    _REPO_ROOT / "build" / "runtime" / "work" / "examples" / "hot_path" / "data_map.json"
)

# ============================================================================
# Private Helpers
# ============================================================================


def _definitions() -> object:
    """Project every demo scenario into Dagster definitions and merge them in order."""
    quant_daily = build_quant_daily_dagster_projection_bundle(
        checkpoint_path=Path("snapshot_checkpoint.json"),
        trade_date="2026-01-02",
    ).projection("definitions")
    hot_path = build_hot_path_l1_skeleton_dagster_projection_bundle(
        data_map_path=_DATA_MAP_PATH
    ).projection("definitions")
    archive = build_archive_dagster_projection_bundle().projection("definitions")
    lake = build_lake_export_dagster_projection_bundle().projection("definitions")
    research = build_research_dagster_projection_bundle().projection("definitions")
    compare = build_compare_dagster_projection_bundle().projection("definitions")
    return merge_dagster_definitions((quant_daily, hot_path, archive, lake, research, compare))


# ============================================================================
# Public API
# ============================================================================

defs = _definitions()
