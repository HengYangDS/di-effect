"""Canonical compiled-source builders for quant daily orchestrator projections.

Responsibility: build compiled orchestration sources for the quant daily example once per scenario
variant.
Usage: import from tool entrypoints and focused tests before projecting into provider adapters.
Boundary: scenario assembly and compilation only; provider projection stays in adapters.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.runtime.context import RunContext
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource

# ============================================================================
# Types and Constants
# ============================================================================

QUANT_DAILY_VARIANT_BASE = 'base'
QUANT_DAILY_VARIANT_AIRFLOW = 'airflow'
_DEFAULT_CHECKPOINT_PATH = Path('snapshot_checkpoint.json')
_DEFAULT_TRADE_DATE = '2026-01-02'

# ============================================================================
# Public API
# ============================================================================


def build_quant_daily_compiled_source(
    *,
    variant: str = QUANT_DAILY_VARIANT_BASE,
    checkpoint_path: Optional[Path] = None,
    trade_date: Optional[str] = None,
    run_context: Optional[RunContext] = None,
) -> CompiledOrchestrationSource:
    """Return one canonical compiled orchestration source for the quant daily example."""
    spec = _build_quant_daily_spec(
        variant=variant,
        checkpoint_path=checkpoint_path or _DEFAULT_CHECKPOINT_PATH,
        trade_date=trade_date or _DEFAULT_TRADE_DATE,
        run_context=run_context,
    )
    return compile_orchestration_source(spec, None)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_quant_daily_spec(
    *,
    variant: str,
    checkpoint_path: Path,
    trade_date: str,
    run_context: Optional[RunContext],
) -> PipelineSpec:
    """Return one scenario spec for the requested quant daily projection variant."""
    if variant == QUANT_DAILY_VARIANT_BASE:
        from examples.quant_scenarios._daily_factor_pipeline._pipeline.pipelines import (
            _build_quant_daily_pipeline,
        )

        return _build_quant_daily_pipeline(
            checkpoint_path=checkpoint_path,
            trade_date=trade_date,
            run_context=run_context,
        )
    if variant == QUANT_DAILY_VARIANT_AIRFLOW:
        from examples.quant_scenarios._daily_factor_pipeline._airflow.pipeline import (
            _build_quant_daily_airflow_pipeline,
        )

        return _build_quant_daily_airflow_pipeline(
            checkpoint_path=checkpoint_path,
            trade_date=trade_date,
            run_context=run_context,
        )
    msg = f"variant must be one of 'base' or 'airflow' (got {variant!r})"
    raise ValueError(msg)
