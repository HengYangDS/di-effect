"""Airflow DAG for quant daily CDC + factor computation (compiled from PipelineSpec)."""

# ============================================================================
# Imports
# ============================================================================

import os  # noqa: I001 - keep section spacing aligned with module layout rules
import sys
from pathlib import Path

# ============================================================================
# Local Imports
# ============================================================================

from di_effect_orchestration.airflow import AirflowAdapter
from examples.quant_scenarios._daily_factor_pipeline.airflow import (
    _build_quant_daily_airflow_pipeline,
)
from examples.quant_scenarios._daily_factor_pipeline.airflow import _run_quant_daily_airflow_step

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_repo_paths() -> None:
    """Bootstrap repo paths."""
    repo_root = Path(os.environ.get('DI_EFFECT_REPO', '/opt/airflow/di-effect'))
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    packages_dir = repo_root / 'packages'
    if not packages_dir.exists():
        return
    for entry in sorted(packages_dir.iterdir()):
        if not entry.is_dir():
            continue
        src = entry / 'src'
        if src.is_dir() and str(src) not in sys.path:
            sys.path.insert(0, str(src))


def _task_factory(_spec, step, _payload):
    """Return task factory."""
    return {
        'python_callable': _run_quant_daily_airflow_step,
        'op_kwargs': {'step_name': step.name},
    }


def _build_dag():
    """Build DAG definition."""
    _bootstrap_repo_paths()
    spec = _build_quant_daily_airflow_pipeline()
    return AirflowAdapter(export_format='dag', task_factory=_task_factory).export(spec)


# ============================================================================
# Definitions
# ============================================================================

dag = _build_dag()
