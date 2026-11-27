"""Scenario projection helpers for quant daily orchestration surfaces.

Responsibility: compile the quant daily scenario once and project it into orchestrator surfaces.
Usage: import from tool entrypoints and focused tests that need provider projections.
Boundary: scenario defaults and projection wiring only; adapter semantics stay in platform modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.runtime.context import RunContext
from di_effect_orchestration.platforms.airflow import build_airflow_projection_bundle
from di_effect_orchestration.platforms.dagster import build_dagster_projection_bundle
from di_effect_orchestration.platforms.dolphinscheduler import (
    build_dolphinscheduler_projection_bundle,
)
from di_effect_orchestration.platforms.prefect import build_prefect_projection_bundle
from di_effect_orchestration.runtime.projection_bundle import OrchestrationProjectionBundle

# isort: split
from examples.data_platform.quant._daily_factor_pipeline._airflow.execution import (
    _run_quant_daily_airflow_step,
)
from examples.data_platform.quant._daily_factor_pipeline._orchestration import (
    QUANT_DAILY_VARIANT_AIRFLOW,
)
from examples.data_platform.quant._daily_factor_pipeline._orchestration import (
    build_quant_daily_compiled_source,
)

# ============================================================================
# Public API
# ============================================================================


def build_quant_daily_airflow_projection_bundle(
    *,
    checkpoint_path: Path | None = None,
    trade_date: str | None = None,
    run_context: RunContext | None = None,
) -> OrchestrationProjectionBundle:
    """Return Airflow projections for the quant daily scenario."""
    source = build_quant_daily_compiled_source(
        variant=QUANT_DAILY_VARIANT_AIRFLOW,
        checkpoint_path=checkpoint_path,
        trade_date=trade_date,
        run_context=run_context,
    )
    return build_airflow_projection_bundle(source, task_factory=_quant_daily_airflow_task_factory)


def build_quant_daily_dagster_projection_bundle(
    *,
    checkpoint_path: Path | None = None,
    trade_date: str | None = None,
    run_context: RunContext | None = None,
    include_job: bool = False,
) -> OrchestrationProjectionBundle:
    """Return Dagster projections for the quant daily scenario."""
    source = build_quant_daily_compiled_source(
        checkpoint_path=checkpoint_path,
        trade_date=trade_date,
        run_context=run_context,
    )
    return build_dagster_projection_bundle(source, include_job=include_job)


def build_quant_daily_prefect_projection_bundle(
    *,
    checkpoint_path: Path | None = None,
    trade_date: str | None = None,
    run_context: RunContext | None = None,
    include_flow: bool = True,
) -> OrchestrationProjectionBundle:
    """Return Prefect projections for the quant daily scenario."""
    source = build_quant_daily_compiled_source(
        checkpoint_path=checkpoint_path,
        trade_date=trade_date,
        run_context=run_context,
    )
    return build_prefect_projection_bundle(source, include_flow=include_flow)


def build_quant_daily_dolphinscheduler_projection_bundle(
    *,
    checkpoint_path: Path | None = None,
    trade_date: str | None = None,
    run_context: RunContext | None = None,
    base_url: str | None = None,
    project_code: str | None = None,
    token: str | None = None,
) -> OrchestrationProjectionBundle:
    """Return DolphinScheduler projections for the quant daily scenario."""
    source = build_quant_daily_compiled_source(
        checkpoint_path=checkpoint_path,
        trade_date=trade_date,
        run_context=run_context,
    )
    return build_dolphinscheduler_projection_bundle(
        source,
        base_url=base_url,
        project_code=project_code,
        token=token,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _quant_daily_airflow_task_factory(_source: object, task: object) -> object:
    """Return the Airflow task factory for the quant daily projection."""
    return {
        "python_callable": _run_quant_daily_airflow_step,
        "op_kwargs": {"step_name": task.name},
    }
