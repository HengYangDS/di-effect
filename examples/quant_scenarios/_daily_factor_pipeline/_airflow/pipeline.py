"""Airflow pipeline builders for the quant daily factor example.

Responsibility: Derive one Airflow-oriented pipeline overlay from the canonical quant daily spec.
Usage: Imported by the Airflow tool surface and example step runners.
Boundary: Adds example-specific bootstrap and cleanup steps only; core business graph stays canonical.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import di_effect_compat.runtime.attrs as attrs  # noqa: PLR0402
from di_effect_data.checkpoints.stores.file import FileCheckpointStore
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.runtime.context import RunContext
from examples.quant_scenarios._daily_factor_pipeline._pipeline.pipelines import (
    _build_quant_daily_pipeline,
)
from examples.quant_scenarios._daily_factor_pipeline.constants import CHECKPOINT_KEY
from examples.quant_scenarios._daily_factor_pipeline.constants import DOS_RESOURCE_URI
from examples.quant_scenarios._daily_factor_pipeline.constants import TABLE_NAME
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _connect_dolphindb_from_env
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _ddb_env_config
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _reset_dolphindb_tables
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _run_dolphindb_factor_code
from examples.quant_scenarios._daily_factor_pipeline.factors import _compute_factors
from examples.quant_scenarios._daily_factor_pipeline.factors import _factor_stats_from_rows
from examples.quant_scenarios._daily_factor_pipeline.mysql import _connect_mysql_from_env
from examples.quant_scenarios._daily_factor_pipeline.mysql import _seed_mysql_snapshots
from examples.quant_scenarios._daily_factor_pipeline.runtime import _resolve_airflow_trade_date
from examples.quant_scenarios._daily_factor_pipeline.runtime import _resolve_artifacts_dir
from examples.quant_scenarios._daily_factor_pipeline.runtime import _trade_date
from examples.quant_scenarios._daily_factor_pipeline.runtime import _ts_for
from examples.quant_scenarios._daily_factor_pipeline.types import Row
from examples.solutions.data_platform._shared._run_context import as_of_ts_from_context
from examples.solutions.data_platform._shared._run_context import build_run_context

# ============================================================================
# Types and Constants
# ============================================================================

_AIRFLOW_PIPELINE_NAME = 'a_share_daily_factor'
_DROPPED_STEP_NAMES = ('load_factor_ddb',)

# ============================================================================
# Private Helpers
# ============================================================================


def _make_airflow_seed_step(*, trade_date_default: str, checkpoint_path: Path) -> StepSpec:
    """Return the Airflow-only bootstrap step that seeds MySQL and checkpoint state."""

    @step(name='seed_mysql_snapshot', outputs=('seed_info',))
    def seed_mysql_snapshot() -> Dict[str, object]:
        """Seed the snapshot checkpoint and optional DolphinDB baseline for one trade date."""
        trade_date = _resolve_airflow_trade_date(trade_date_default)
        mysql_conn = _connect_mysql_from_env()
        prev_rows = []
        try:
            seed_date = datetime.strptime(trade_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            prev_rows, _ = _seed_mysql_snapshots(mysql_conn, TABLE_NAME, seed_date)
            store = FileCheckpointStore(str(checkpoint_path))
            store.save(CHECKPOINT_KEY, {'rows': prev_rows, 'updated_at': _ts_for(trade_date, 2)})
        finally:
            closer = getattr(mysql_conn, 'close', None)
            if callable(closer):
                closer()

        ddb_config = _ddb_env_config()
        ddb_session, ddb_enabled = _connect_dolphindb_from_env(
            enabled=ddb_config.get('enabled'),
        )
        if ddb_enabled and ddb_config.get('reset'):
            try:
                _reset_dolphindb_tables(ddb_session)
            finally:
                closer = getattr(ddb_session, 'close', None)
                if callable(closer):
                    closer()

        return {'trade_date': trade_date, 'seed_rows': len(prev_rows)}

    return seed_mysql_snapshot.__di_effect_step_spec__  # type: ignore[attr-defined]


def _make_airflow_compute_factor_step(
    *,
    trade_date_default: str,
    run_context: Optional[RunContext],
) -> StepSpec:
    """Return the Airflow-only factor step with DolphinDB-first fallback semantics."""

    @step(name='compute_factor', inputs=('zipper_expanded',), outputs=('factor_payload',))
    def compute_factor(rows: List[Row]) -> Dict[str, object]:
        """Compute factor rows from zipper inputs, preferring DolphinDB when available."""
        trade_date = _resolve_airflow_trade_date(trade_date_default)
        active_run_context = run_context or build_run_context(
            trade_date=trade_date,
            run_id=f'run_{trade_date}_airflow',
            frequency='1d',
            universe_id='CSI300',
            calendar_id='SSE',
            symbology_id='INTERNAL_V1',
        )
        as_of_ts = as_of_ts_from_context(active_run_context)
        factor_rows = []
        ddb_error = None
        ddb_session, ddb_enabled = _connect_dolphindb_from_env()
        if ddb_enabled and ddb_session is not None:
            try:
                ddb_result = _run_dolphindb_factor_code(
                    ddb_session,
                    code_path=DOS_RESOURCE_URI,
                    trade_date=trade_date,
                    as_of_ts=as_of_ts,
                    source_table='a_share_daily_zipper',
                    target_table='a_share_factor_daily',
                )
                if ddb_result:
                    factor_rows = ddb_result
            except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
                ddb_error = str(exc)
            finally:
                closer = getattr(ddb_session, 'close', None)
                if callable(closer):
                    closer()

        if factor_rows:
            return {
                'rows': factor_rows,
                'stats': _factor_stats_from_rows(factor_rows),
                'dolphindb_error': ddb_error,
                'as_of_ts': as_of_ts,
            }
        return _compute_factors(rows, trade_date=trade_date, as_of_ts=as_of_ts)

    return compute_factor.__di_effect_step_spec__  # type: ignore[attr-defined]


def _make_airflow_cleanup_step() -> StepSpec:
    """Return the Airflow-only cleanup step for XCom externalization artifacts."""

    @step(name='cleanup_xcom')
    def cleanup_xcom() -> Dict[str, object]:
        """Return one placeholder cleanup summary for the Airflow example."""
        return {'removed': 0}

    return cleanup_xcom.__di_effect_step_spec__  # type: ignore[attr-defined]


def _cleanup_parents(steps: Tuple[StepSpec, ...]) -> Tuple[str, ...]:
    """Return sink-step parents that must complete before cleanup executes."""
    return tuple(
        step.name
        for step in steps
        if step.name != 'cleanup_xcom' and 'sink.type' in step.metadata.to_dict()
    )


def _overlay_airflow_pipeline(
    base_spec: PipelineSpec,
    *,
    checkpoint_path: Path,
    trade_date: str,
) -> PipelineSpec:
    """Return the Airflow pipeline overlay on top of the canonical quant daily spec."""
    seed_mysql_snapshot = _make_airflow_seed_step(
        trade_date_default=trade_date,
        checkpoint_path=checkpoint_path,
    )
    compute_factor = _make_airflow_compute_factor_step(
        trade_date_default=trade_date,
        run_context=base_spec.run_context,
    )
    cleanup_xcom = _make_airflow_cleanup_step()

    business_steps = []
    for step_spec in base_spec.ordered_steps():
        if step_spec.name in _DROPPED_STEP_NAMES:
            continue
        if step_spec.name == compute_factor.name:
            business_steps.append(compute_factor)
            continue
        business_steps.append(step_spec)

    steps = (seed_mysql_snapshot, *business_steps, cleanup_xcom)
    base_edges = tuple(
        edge
        for edge in base_spec.deterministic_edges()
        if not any(step_name in _DROPPED_STEP_NAMES for step_name in edge)
    )
    cleanup_edges = tuple((name, cleanup_xcom.name) for name in _cleanup_parents(steps))

    return attrs.evolve(
        base_spec,
        name=_AIRFLOW_PIPELINE_NAME,
        steps=steps,
        edges=(
            *base_edges,
            ('seed_mysql_snapshot', 'extract_mysql_snapshot'),
            *cleanup_edges,
        ),
    )


def _build_quant_daily_airflow_pipeline(
    *,
    checkpoint_path: Optional[Path] = None,
    trade_date: Optional[str] = None,
    run_context: Optional[RunContext] = None,
) -> PipelineSpec:
    """Build the Airflow overlay for the canonical quant daily pipeline."""
    default_trade_date = _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    resolved_trade_date = trade_date or _resolve_airflow_trade_date(default_trade_date)
    resolved_checkpoint_path = checkpoint_path
    if resolved_checkpoint_path is None:
        base_dir, _ = _resolve_artifacts_dir(resolved_trade_date)
        resolved_checkpoint_path = base_dir / 'snapshot_checkpoint.json'

    base_spec = _build_quant_daily_pipeline(
        checkpoint_path=resolved_checkpoint_path,
        trade_date=resolved_trade_date,
        run_context=run_context,
    )
    return _overlay_airflow_pipeline(
        base_spec,
        checkpoint_path=resolved_checkpoint_path,
        trade_date=resolved_trade_date,
    )
