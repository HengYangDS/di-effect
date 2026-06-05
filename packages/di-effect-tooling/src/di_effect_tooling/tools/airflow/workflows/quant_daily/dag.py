"""Airflow DAG for quant daily CDC + factor computation (compiled from PipelineSpec)."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths

# isort: split
from examples.data_platform.quant._daily_factor_pipeline._projections import (
    build_quant_daily_airflow_projection_bundle,
)

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()
dag = build_quant_daily_airflow_projection_bundle().projection('dag')
