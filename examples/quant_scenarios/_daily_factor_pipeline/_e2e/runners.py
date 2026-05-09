"""E2E runners for the quant daily factor example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_data.checkpoints.stores.file import FileCheckpointStore
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from examples.quant_scenarios._daily_factor_pipeline._airflow.execution import (
    _export_airflow_payload,
)
from examples.quant_scenarios._daily_factor_pipeline._e2e.code_artifacts import (
    _register_code_artifacts,
)
from examples.quant_scenarios._daily_factor_pipeline._e2e.code_artifacts import (
    _resolve_dos_code_artifact_path,
)
from examples.quant_scenarios._daily_factor_pipeline._e2e.payload import _build_e2e_payload
from examples.quant_scenarios._daily_factor_pipeline._e2e.state import _E2EPayloadParts
from examples.quant_scenarios._daily_factor_pipeline._e2e.state import _E2ERunState
from examples.quant_scenarios._daily_factor_pipeline._e2e.state import _ensure_pymysql_available
from examples.quant_scenarios._daily_factor_pipeline._e2e.state import _prepare_e2e_state
from examples.quant_scenarios._daily_factor_pipeline._pipeline.io import _build_io_manager
from examples.quant_scenarios._daily_factor_pipeline._pipeline.pipelines import (
    _build_quant_daily_cdc_pipeline,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.pipelines import (
    _build_quant_daily_pipeline,
)
from examples.quant_scenarios._daily_factor_pipeline.artifacts.csv_output import _write_csv
from examples.quant_scenarios._daily_factor_pipeline.constants import CHECKPOINT_KEY
from examples.quant_scenarios._daily_factor_pipeline.constants import DOS_RESOURCE_URI
from examples.quant_scenarios._daily_factor_pipeline.constants import TABLE_NAME
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _connect_dolphindb_from_env
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _ddb_env_config
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _reset_dolphindb_tables
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _run_dolphindb_factor_code
from examples.quant_scenarios._daily_factor_pipeline.mysql import _connect_mysql_from_env
from examples.quant_scenarios._daily_factor_pipeline.mysql import _seed_mysql_snapshots
from examples.quant_scenarios._daily_factor_pipeline.runtime import _resolve_artifacts_dir
from examples.quant_scenarios._daily_factor_pipeline.runtime import _trade_date
from examples.quant_scenarios._daily_factor_pipeline.runtime import _ts_for
from examples.quant_scenarios._daily_factor_pipeline.types import FactorRow
from examples.solutions.data_platform._shared._run_context import as_of_ts_from_context
from examples.solutions.data_platform._shared._run_context import build_run_context

# ============================================================================
# Private Helpers
# ============================================================================


def _run_quant_daily_cdc_pit(*, trade_date: Optional[str] = None) -> Dict[str, object]:
    """Run quant daily cdc pit."""
    _ensure_pymysql_available()
    trade_date = trade_date or _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    base_dir, keep_artifacts = _resolve_artifacts_dir(trade_date)
    checkpoint_path = base_dir / 'snapshot_checkpoint.json'
    mysql_conn = None
    ddb_session = None
    ddb_config = _ddb_env_config()
    ddb_session, ddb_enabled = _connect_dolphindb_from_env(
        enabled=ddb_config.get('enabled'),
    )
    ddb_error = None
    try:
        mysql_conn = _connect_mysql_from_env()
        seed_date = datetime.strptime(trade_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
        prev_rows, _ = _seed_mysql_snapshots(mysql_conn, TABLE_NAME, seed_date)
        store = FileCheckpointStore(str(checkpoint_path))
        store.save(CHECKPOINT_KEY, {'rows': prev_rows, 'updated_at': _ts_for(trade_date, 2)})

        if ddb_enabled and ddb_session is not None and ddb_config.get('reset'):
            _reset_dolphindb_tables(ddb_session)

        spec = _build_quant_daily_cdc_pipeline(
            checkpoint_path=checkpoint_path, trade_date=trade_date
        )
        io_manager = _build_io_manager(
            mysql_conn=mysql_conn,
            ddb_session=ddb_session,
            base_dir=base_dir,
            ddb_enabled=ddb_enabled,
        )
        result = run_pipeline_with_io(spec, io_manager)
        expanded_zipper = result.datasets.get('zipper_expanded') or []
        return {
            'name': spec.name,
            'rows_in': len(result.datasets.get('daily_snapshot') or []),
            'cdc_events': len(result.datasets.get('cdc_events') or []),
            'zipper_rows': len(expanded_zipper),
            'sinks_written': {
                'zipper': (base_dir / 'a_share_daily_zipper.json').exists() or ddb_enabled,
                'checkpoint': (base_dir / 'cdc_checkpoint.json').exists(),
                'watermark': (base_dir / 'cdc_watermark.json').exists(),
            },
            'artifacts_dir': str(base_dir),
            'dolphindb': {'enabled': ddb_enabled, 'error': ddb_error},
        }
    finally:
        if mysql_conn is not None:
            closer = getattr(mysql_conn, 'close', None)
            if callable(closer):
                closer()
        if ddb_session is not None:
            closer = getattr(ddb_session, 'close', None)
            if callable(closer):
                closer()
        if not keep_artifacts:
            shutil.rmtree(str(base_dir), ignore_errors=True)


def _run_quant_daily_factor_ddb(*, trade_date: Optional[str] = None) -> Dict[str, object]:
    """Run quant daily factor ddb."""
    trade_date = trade_date or _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    base_dir, keep_artifacts = _resolve_artifacts_dir(trade_date)
    ddb_session = None
    ddb_config = _ddb_env_config()
    ddb_session, ddb_enabled = _connect_dolphindb_from_env(
        enabled=ddb_config.get('enabled'),
    )
    ddb_error = None
    try:
        run_context = build_run_context(
            trade_date=trade_date,
            run_id=f'run_{trade_date}_factor_ddb',
            frequency='1d',
            universe_id='CSI300',
            calendar_id='SSE',
            symbology_id='INTERNAL_V1',
        )
        as_of_ts = as_of_ts_from_context(run_context)
        factor_rows: List[FactorRow] = []
        if ddb_enabled and ddb_session is not None:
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
                _write_csv(base_dir / 'a_share_factor_daily.csv', factor_rows)
        return {
            'factor_rows': len(factor_rows),
            'factor_csv': (base_dir / 'a_share_factor_daily.csv').exists(),
            'dolphindb': {'enabled': ddb_enabled, 'error': ddb_error},
            'as_of_ts': as_of_ts,
            'artifacts_dir': str(base_dir),
        }
    finally:
        if ddb_session is not None:
            closer = getattr(ddb_session, 'close', None)
            if callable(closer):
                closer()
        if not keep_artifacts:
            shutil.rmtree(str(base_dir), ignore_errors=True)


def _maybe_run_e2e_dolphindb_factor(
    *,
    state: _E2ERunState,
    code_path: Path,
    factor_rows: List[FactorRow],
) -> Tuple[List[FactorRow], Optional[str]]:
    """Maybe run e2e dolphindb factor."""
    if not (state.ddb_enabled and state.ddb_session is not None):
        return factor_rows, state.ddb_error
    ddb_error = state.ddb_error
    try:
        ddb_result = _run_dolphindb_factor_code(
            state.ddb_session,
            code_path=code_path,
            trade_date=state.trade_date,
            as_of_ts=state.as_of_ts,
            source_table='a_share_daily_zipper',
            target_table='a_share_factor_daily',
        )
        if ddb_result:
            factor_rows = ddb_result
            _write_csv(state.base_dir / 'a_share_factor_daily.csv', factor_rows)
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
        ddb_error = str(exc)
    return factor_rows, ddb_error


def _run_quant_daily_e2e() -> Dict[str, object]:
    """Run quant daily e2e."""
    _ensure_pymysql_available()
    state = _prepare_e2e_state()
    try:
        spec = _build_quant_daily_pipeline(
            checkpoint_path=state.checkpoint_path,
            trade_date=state.trade_date,
            run_context=state.run_context,
        )
        io_manager = _build_io_manager(
            mysql_conn=state.mysql_conn,
            ddb_session=state.ddb_session,
            base_dir=state.base_dir,
            ddb_enabled=state.ddb_enabled,
        )
        result = run_pipeline_with_io(spec, io_manager)
        expanded_zipper = result.datasets.get('zipper_expanded') or []
        factor_rows = result.datasets.get('factor_rows') or []
        factor_stats = result.datasets.get('factor_stats') or {}
        quality_snapshot = result.datasets.get('quality_snapshot') or {}
        quality_factor = result.datasets.get('quality_factor') or {}

        code_artifacts_info = _register_code_artifacts(state.base_dir)
        dos_code_artifact_path = _resolve_dos_code_artifact_path(code_artifacts_info)
        airflow_payload = _export_airflow_payload(spec)
        factor_rows, ddb_error = _maybe_run_e2e_dolphindb_factor(
            state=state,
            code_path=dos_code_artifact_path,
            factor_rows=factor_rows,
        )

        parts = _E2EPayloadParts(
            spec=spec,
            result=result,
            expanded_zipper=expanded_zipper,
            factor_rows=factor_rows,
            factor_stats=factor_stats,
            quality_snapshot=quality_snapshot,
            quality_factor=quality_factor,
            airflow_payload=airflow_payload,
            code_artifacts_info=code_artifacts_info,
            ddb_error=ddb_error,
        )
        return _build_e2e_payload(state=state, parts=parts)
    finally:
        if state.mysql_conn is not None:
            closer = getattr(state.mysql_conn, 'close', None)
            if callable(closer):
                closer()
        if state.ddb_session is not None:
            closer = getattr(state.ddb_session, 'close', None)
            if callable(closer):
                closer()
        if not state.keep_artifacts:
            shutil.rmtree(str(state.base_dir), ignore_errors=True)


def _build_quant_daily_e2e_payload() -> Dict[str, object]:
    """Build quant daily e2e payload."""
    payload = _run_quant_daily_e2e()
    payload['steps'] = (
        'extract_mysql_snapshot',
        'quality_snapshot',
        'build_cdc',
        'select_events',
        'select_checkpoint',
        'select_watermark',
        'merge_zipper',
        'expand_zipper',
        'compute_factor',
        'select_factor_rows',
        'quality_factor',
        'select_factor_stats',
        'load_zipper_ddb',
        'load_factor_ddb',
        'load_factor_csv',
        'load_checkpoint',
        'load_watermark',
        'load_factor_stats',
        'load_quality_snapshot',
        'load_quality_factor',
    )
    return payload
