"""Airflow DAG for quant daily CDC + factor computation (compiled from PipelineSpec)."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_orchestration.airflow import AirflowAdapter

# ============================================================================
# Local Imports
# ============================================================================

# isort: split
from di_effect_tooling.repo.bootstrap import bootstrap_repo_paths
from examples.quant_scenarios._daily_factor_pipeline.airflow import (
    _build_quant_daily_airflow_pipeline,
)
from examples.quant_scenarios._daily_factor_pipeline.airflow import _run_quant_daily_airflow_step

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = bootstrap_repo_paths(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _task_factory(_spec, step, _payload):
    """Return task factory."""
    return {
        'python_callable': _run_quant_daily_airflow_step,
        'op_kwargs': {'step_name': step.name},
    }


def _build_dag():
    """Build DAG definition."""
    spec = _build_quant_daily_airflow_pipeline()
    return AirflowAdapter(export_format='dag', task_factory=_task_factory).export(spec)


# ============================================================================
# Definitions
# ============================================================================

dag = _build_dag()
