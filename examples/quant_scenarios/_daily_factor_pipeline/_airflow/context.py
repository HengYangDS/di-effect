"""Airflow context helpers for the quant daily factor example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping

from di_effect_compat.attrs import frozen
from examples.quant_scenarios._daily_factor_pipeline.runtime import _resolve_airflow_run_id
from examples.quant_scenarios._daily_factor_pipeline.runtime import _resolve_airflow_trade_date
from examples.quant_scenarios._daily_factor_pipeline.runtime import _resolve_airflow_try_number
from examples.quant_scenarios._daily_factor_pipeline.runtime import _resolve_artifacts_dir

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class _AirflowStepContext:
    """Private Airflow Step Context."""

    trade_date: str
    base_dir: Path
    run_id: str
    attempt: int


# ============================================================================
# Helpers
# ============================================================================


def _build_airflow_step_context(context: Mapping[str, object]) -> _AirflowStepContext:
    """Build airflow step context."""
    trade_date = _resolve_airflow_trade_date()
    base_dir, _ = _resolve_artifacts_dir(trade_date)
    return _AirflowStepContext(
        trade_date=trade_date,
        base_dir=base_dir,
        run_id=_resolve_airflow_run_id(context),
        attempt=_resolve_airflow_try_number(context),
    )
