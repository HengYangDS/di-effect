"""Scenario projection helpers for data-platform orchestration surfaces.

Responsibility: compile hot-path scenarios once and project them into orchestrator surfaces.
Usage: import from tool entrypoints and focused tests that need provider projections.
Boundary: scenario defaults and projection wiring only; adapter semantics stay in platform modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_orchestration.platforms.airflow import build_airflow_projection_bundle
from di_effect_orchestration.platforms.dagster import build_dagster_projection_bundle
from di_effect_orchestration.runtime.projection_bundle import OrchestrationProjectionBundle

# isort: split
from examples.solutions.data_platform._airflow.execution import _run_hot_path_reconcile_step
from examples.solutions.data_platform._orchestration import (
    build_hot_path_l1_skeleton_compiled_source,
)
from examples.solutions.data_platform._orchestration import build_hot_path_reconcile_compiled_source

# ============================================================================
# Public API
# ============================================================================


def build_hot_path_reconcile_airflow_projection_bundle(
    *,
    data_map_path: Optional[Path] = None,
) -> OrchestrationProjectionBundle:
    """Return Airflow projections for the hot-path reconcile scenario."""
    source = build_hot_path_reconcile_compiled_source(data_map_path=data_map_path)
    return build_airflow_projection_bundle(source, task_factory=_hot_path_reconcile_task_factory)


def build_hot_path_l1_skeleton_dagster_projection_bundle(
    *,
    data_map_path: Optional[Path] = None,
    include_job: bool = False,
) -> OrchestrationProjectionBundle:
    """Return Dagster projections for the hot-path L1 skeleton scenario."""
    source = build_hot_path_l1_skeleton_compiled_source(data_map_path=data_map_path)
    return build_dagster_projection_bundle(source, include_job=include_job)


# ============================================================================
# Private Helpers
# ============================================================================


def _hot_path_reconcile_task_factory(_source: object, task: object) -> object:
    """Return the Airflow task factory for the hot-path reconcile projection."""
    return {
        'python_callable': _run_hot_path_reconcile_step,
        'op_kwargs': {'step_name': task.name},
    }
