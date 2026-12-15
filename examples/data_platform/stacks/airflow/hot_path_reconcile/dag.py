"""Airflow DAG for hot path reconcile and PIT finalize (compiled from PipelineSpec).

Responsibility: expose the hot-path reconcile Airflow projection as the module-level ``dag``.
Usage: an Airflow deployment parses this folder when ``AIRFLOW__CORE__DAGS_FOLDER`` names
``examples/data_platform/stacks/airflow``; the repository root must be on ``sys.path``.
Boundary: projection lookup only; the scenario and its compilation stay under ``examples/``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from examples.data_platform.hot_path._projections import (
    build_hot_path_reconcile_airflow_projection_bundle,
)

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parents[5]
_DATA_MAP_PATH = (
    _REPO_ROOT / "build" / "runtime" / "work" / "examples" / "hot_path" / "data_map.json"
)
dag = build_hot_path_reconcile_airflow_projection_bundle(data_map_path=_DATA_MAP_PATH).projection(
    "dag"
)
