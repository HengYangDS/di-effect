"""Airflow DAG for hot path reconcile and PIT finalize (compiled from PipelineSpec)."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths

# isort: split
from examples.solutions.data_platform._projections import (
    build_hot_path_reconcile_airflow_projection_bundle,
)

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()
_DATA_MAP_PATH = _REPO_ROOT / 'var' / 'tools' / 'data_map' / 'data_map.json'
dag = build_hot_path_reconcile_airflow_projection_bundle(data_map_path=_DATA_MAP_PATH).projection(
    'dag'
)
