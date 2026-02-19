# ruff: noqa: I001
"""Airflow DAG for quant daily CDC + factor computation (compiled from PipelineSpec)."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path

# ============================================================================
# Local Imports
# ============================================================================

from di_effect_orchestration.airflow import AirflowAdapter
from examples.data_platform.e2e.quant_daily_e2e import build_quant_daily_airflow_pipeline
from examples.data_platform.e2e.quant_daily_e2e import run_quant_daily_airflow_step

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_repo_paths() -> None:
    """Internal helper for bootstrap repo paths."""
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
    """Internal helper for task factory."""
    return {
        'python_callable': run_quant_daily_airflow_step,
        'op_kwargs': {'step_name': step.name},
    }


# ============================================================================
# Module State
# ============================================================================

_BOOTSTRAP = _bootstrap_repo_paths()

_SPEC = build_quant_daily_airflow_pipeline()


dag = AirflowAdapter(export_format='dag', task_factory=_task_factory).export(_SPEC)
