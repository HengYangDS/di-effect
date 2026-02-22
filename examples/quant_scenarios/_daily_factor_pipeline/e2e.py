"""E2E runners for the quant daily factor example.

Responsibility: Run end-to-end demo flows and build output payloads.
Usage: Invoked by tests and example entrypoints.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_compat.attrs import mutable
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_data.checkpoints import FileCheckpointStore
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.runtime import RunContext
from di_effect_data.script_registry import ScriptArtifact
from di_effect_data.script_registry import ScriptRegistry
from di_effect_data.script_registry import compute_hash_path
from di_effect_db.dolphindb.client import create_dolphindb_session
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from examples.solutions.data_platform._shared._run_context_utils import as_of_ts_from_context
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

from examples.quant_scenarios._daily_factor_pipeline.airflow import _export_airflow_payload
from examples.quant_scenarios._daily_factor_pipeline.core import CHECKPOINT_KEY
from examples.quant_scenarios._daily_factor_pipeline.core import DOS_PATH
from examples.quant_scenarios._daily_factor_pipeline.core import DOLPHINDB
from examples.quant_scenarios._daily_factor_pipeline.core import SQL_PATH
from examples.quant_scenarios._daily_factor_pipeline.core import TABLE_NAME
from examples.quant_scenarios._daily_factor_pipeline.core import FactorRow
from examples.quant_scenarios._daily_factor_pipeline.core import Row
from examples.quant_scenarios._daily_factor_pipeline.core import _connect_mysql_from_env
from examples.quant_scenarios._daily_factor_pipeline.core import _resolve_artifacts_dir
from examples.quant_scenarios._daily_factor_pipeline.core import _reset_dolphindb_tables
from examples.quant_scenarios._daily_factor_pipeline.core import _run_dolphindb_factor_script
from examples.quant_scenarios._daily_factor_pipeline.core import _seed_mysql_snapshots
from examples.quant_scenarios._daily_factor_pipeline.core import _trade_date
from examples.quant_scenarios._daily_factor_pipeline.core import _ts_for
from examples.quant_scenarios._daily_factor_pipeline.core import _write_csv
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _build_io_manager
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _build_quant_daily_cdc_pipeline
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _build_quant_daily_pipeline

# ============================================================================
# Helpers
# ============================================================================

# E2E Runners


def _run_quant_daily_cdc_pit(*, trade_date: Optional[str] = None) -> Dict[str, object]:
    if not optional_available(optional('pymysql')):
        raise RuntimeError('pymysql is required to run the quant daily cdc demo')
    trade_date = trade_date or _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    base_dir, keep_artifacts = _resolve_artifacts_dir(trade_date)
    checkpoint_path = base_dir / 'snapshot_checkpoint.json'
    mysql_conn = None
    ddb_session = None
    ddb_enabled = get_env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False)
    reset_ddb = get_env_bool('DI_EFFECT_E2E_RESET_DOLPHINDB', default=True)
    ddb_error = None
    try:
        mysql_conn = _connect_mysql_from_env()
        seed_date = datetime.strptime(trade_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
        prev_rows, _ = _seed_mysql_snapshots(mysql_conn, TABLE_NAME, seed_date)
        store = FileCheckpointStore(str(checkpoint_path))
        store.save(CHECKPOINT_KEY, {'rows': prev_rows, 'updated_at': _ts_for(trade_date, 2)})

        if ddb_enabled and optional_available(DOLPHINDB):
            ddb_session = create_dolphindb_session(
                get_env('DI_EFFECT_IT_DOLPHINDB_URL') or 'localhost:8848',
                user=get_env('DI_EFFECT_IT_DOLPHINDB_USER'),
                password=get_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
            )
            if reset_ddb:
                _reset_dolphindb_tables(ddb_session)
        else:
            ddb_enabled = False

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
    trade_date = trade_date or _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    base_dir, keep_artifacts = _resolve_artifacts_dir(trade_date)
    ddb_session = None
    ddb_enabled = get_env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False)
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
        if ddb_enabled and optional_available(DOLPHINDB):
            ddb_session = create_dolphindb_session(
                get_env('DI_EFFECT_IT_DOLPHINDB_URL') or 'localhost:8848',
                user=get_env('DI_EFFECT_IT_DOLPHINDB_USER'),
                password=get_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
            )
        else:
            ddb_enabled = False

        factor_rows: List[FactorRow] = []
        if ddb_enabled and ddb_session is not None:
            ddb_result = _run_dolphindb_factor_script(
                ddb_session,
                script_path=DOS_PATH,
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


def _register_scripts(base_dir: Path) -> Dict[str, object]:
    """Register scripts."""
    registry = ScriptRegistry()
    sql_artifact = ScriptArtifact(
        script_id='a_share_daily_snapshot_sql',
        path=str(SQL_PATH),
        hash=compute_hash_path(str(SQL_PATH)),
        owner='quant-research',
        reads=(TABLE_NAME,),
        writes=('daily_snapshot',),
        tags=('researcher', 'sql'),
    )
    dos_artifact = ScriptArtifact(
        script_id='quant_factor_daily',
        path=str(DOS_PATH),
        hash=compute_hash_path(str(DOS_PATH)),
        owner='quant-research',
        reads=('a_share_daily_zipper',),
        writes=('a_share_factor_daily',),
        tags=('researcher', 'dos'),
    )
    registry.register(sql_artifact)
    registry.register(dos_artifact)
    registry_path = base_dir / 'script_registry.json'
    registry.save_json(str(registry_path))
    return {
        'registry_path': str(registry_path),
        'scripts': [sql_artifact.to_dict(), dos_artifact.to_dict()],
    }


@mutable
class _E2ERunState:
    trade_date: str
    base_dir: Path
    keep_artifacts: bool
    checkpoint_path: Path
    run_context: RunContext
    as_of_ts: str
    mysql_conn: object
    ddb_session: Optional[object]
    ddb_enabled: bool
    ddb_error: Optional[str]


@frozen
class _E2EPayloadParts:
    spec: PipelineSpec
    result: object
    expanded_zipper: List[Row]
    factor_rows: List[FactorRow]
    factor_stats: Mapping[str, object]
    quality_snapshot: Mapping[str, object]
    quality_factor: Mapping[str, object]
    airflow_payload: Mapping[str, object]
    script_registry_info: Mapping[str, object]
    ddb_error: Optional[str]


def _ensure_pymysql_available() -> None:
    if not optional_available(optional('pymysql')):
        raise RuntimeError('pymysql is required to run the quant daily e2e demo')


def _prepare_e2e_state() -> _E2ERunState:
    trade_date = _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    base_dir, keep_artifacts = _resolve_artifacts_dir(trade_date)
    checkpoint_path = base_dir / 'snapshot_checkpoint.json'
    mysql_conn = _connect_mysql_from_env()
    run_context = build_run_context(
        trade_date=trade_date,
        run_id=f'run_{trade_date}_e2e',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    as_of_ts = as_of_ts_from_context(run_context)
    prev_rows, _ = _seed_mysql_snapshots(
        mysql_conn, TABLE_NAME, datetime(2026, 1, 2, tzinfo=timezone.utc)
    )
    store = FileCheckpointStore(str(checkpoint_path))
    store.save(CHECKPOINT_KEY, {'rows': prev_rows, 'updated_at': _ts_for(trade_date, 2)})

    ddb_enabled = get_env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False)
    reset_ddb = get_env_bool('DI_EFFECT_E2E_RESET_DOLPHINDB', default=True)
    ddb_session = None
    if ddb_enabled and optional_available(DOLPHINDB):
        ddb_session = create_dolphindb_session(
            get_env('DI_EFFECT_IT_DOLPHINDB_URL') or 'localhost:8848',
            user=get_env('DI_EFFECT_IT_DOLPHINDB_USER'),
            password=get_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
        )
        if reset_ddb:
            _reset_dolphindb_tables(ddb_session)
    else:
        ddb_enabled = False

    return _E2ERunState(
        trade_date=trade_date,
        base_dir=base_dir,
        keep_artifacts=keep_artifacts,
        checkpoint_path=checkpoint_path,
        run_context=run_context,
        as_of_ts=as_of_ts,
        mysql_conn=mysql_conn,
        ddb_session=ddb_session,
        ddb_enabled=ddb_enabled,
        ddb_error=None,
    )


def _resolve_dos_script_path(script_registry_info: Mapping[str, object]) -> Path:
    dos_script_path = DOS_PATH
    for script in script_registry_info.get('scripts', []):
        if script.get('script.id') == 'quant_factor_daily':
            path_value = script.get('script.path')
            if path_value:
                dos_script_path = Path(str(path_value))
            break
    return dos_script_path


def _maybe_run_e2e_dolphindb_factor(
    *,
    state: _E2ERunState,
    script_path: Path,
    factor_rows: List[FactorRow],
) -> Tuple[List[FactorRow], Optional[str]]:
    if not (state.ddb_enabled and state.ddb_session is not None):
        return factor_rows, state.ddb_error
    ddb_error = state.ddb_error
    try:
        ddb_result = _run_dolphindb_factor_script(
            state.ddb_session,
            script_path=script_path,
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


def _build_e2e_payload(*, state: _E2ERunState, parts: _E2EPayloadParts) -> Dict[str, object]:
    return {
        'name': parts.spec.name,
        'edges': parts.spec.edges,
        'mermaid': export_mermaid(parts.spec),
        'rows_in': len(parts.result.datasets.get('daily_snapshot') or []),
        'cdc_events': len(parts.result.datasets.get('cdc_events') or []),
        'zipper_rows': len(parts.expanded_zipper),
        'factor_rows': len(parts.factor_rows),
        'factor_stats': dict(parts.factor_stats),
        'quality_snapshot': dict(parts.quality_snapshot),
        'quality_factor': dict(parts.quality_factor),
        'as_of_ts': state.as_of_ts,
        'checkpoint': parts.result.datasets.get('cdc_checkpoint') or {},
        'watermark': parts.result.datasets.get('cdc_watermark') or {},
        'zipper_sample': parts.expanded_zipper[:3],
        'factor_sample': parts.factor_rows[:3],
        'sinks_written': {
            'zipper': (state.base_dir / 'a_share_daily_zipper.json').exists() or state.ddb_enabled,
            'factor_csv': (state.base_dir / 'a_share_factor_daily.csv').exists(),
            'checkpoint': (state.base_dir / 'cdc_checkpoint.json').exists(),
            'watermark': (state.base_dir / 'cdc_watermark.json').exists(),
            'quality_snapshot': (state.base_dir / 'quality_snapshot.json').exists(),
            'quality_factor': (state.base_dir / 'quality_factor.json').exists(),
        },
        'airflow_export': dict(parts.airflow_payload),
        'script_registry': dict(parts.script_registry_info),
        'dolphindb': {'enabled': state.ddb_enabled, 'error': parts.ddb_error},
        'artifacts_dir': str(state.base_dir),
    }


def _run_quant_daily_e2e() -> Dict[str, object]:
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

        script_registry_info = _register_scripts(state.base_dir)
        dos_script_path = _resolve_dos_script_path(script_registry_info)
        airflow_payload = _export_airflow_payload(spec)
        factor_rows, ddb_error = _maybe_run_e2e_dolphindb_factor(
            state=state,
            script_path=dos_script_path,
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
            script_registry_info=script_registry_info,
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


# ============================================================================
