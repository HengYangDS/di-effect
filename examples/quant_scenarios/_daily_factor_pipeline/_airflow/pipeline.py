"""Airflow pipeline builders for the quant daily factor example."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_data.cdc.checkpoint import build_checkpoint
from di_effect_data.cdc.checkpoint import build_watermark
from di_effect_data.cdc.events import normalize_cdc_events
from di_effect_data.cdc.zipper import apply_cdc_events
from di_effect_data.checkpoints import FileCheckpointStore
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.io_spec.files import file_sink
from di_effect_data.metadata_keys import RESOURCE_URI as RESOURCE_URI_KEY
from di_effect_data.metadata_keys import SQL_DIALECT as SQL_DIALECT_KEY
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_data.runtime import RunContext
from examples.quant_scenarios._daily_factor_pipeline.constants import CHECKPOINT_KEY
from examples.quant_scenarios._daily_factor_pipeline.constants import DOS_RESOURCE_URI
from examples.quant_scenarios._daily_factor_pipeline.constants import SQL_RESOURCE_URI
from examples.quant_scenarios._daily_factor_pipeline.constants import TABLE_NAME
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _connect_dolphindb_from_env
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _ddb_env_config
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _reset_dolphindb_tables
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _run_dolphindb_factor_script
from examples.quant_scenarios._daily_factor_pipeline.factors import _compute_factors
from examples.quant_scenarios._daily_factor_pipeline.factors import _factor_stats_from_rows
from examples.quant_scenarios._daily_factor_pipeline.mysql import _connect_mysql_from_env
from examples.quant_scenarios._daily_factor_pipeline.mysql import _seed_mysql_snapshots
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _build_quant_daily_source
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _make_expand_zipper_step
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _make_merge_zipper_step
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _make_quality_factor_step
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _make_quality_snapshot_step
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _make_select_checkpoint_step
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _make_select_events_step
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _make_select_factor_rows_step
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _make_select_factor_stats_step
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _make_select_watermark_step
from examples.quant_scenarios._daily_factor_pipeline.runtime import _resolve_airflow_trade_date
from examples.quant_scenarios._daily_factor_pipeline.runtime import _resolve_artifacts_dir
from examples.quant_scenarios._daily_factor_pipeline.runtime import _trade_date
from examples.quant_scenarios._daily_factor_pipeline.runtime import _ts_for
from examples.quant_scenarios._daily_factor_pipeline.snapshot import _build_cdc_events
from examples.quant_scenarios._daily_factor_pipeline.types import FactorRow
from examples.quant_scenarios._daily_factor_pipeline.types import Row
from examples.quant_scenarios._daily_factor_pipeline.zipper import _load_zipper_state
from examples.quant_scenarios._daily_factor_pipeline.zipper import _save_zipper_state
from examples.solutions.data_platform._shared._run_context import as_of_ts_from_context
from examples.solutions.data_platform._shared._run_context import build_run_context

# ============================================================================
# Helpers
# ============================================================================


def _build_airflow_sinks() -> Dict[str, object]:
    """Build airflow sinks."""
    sink_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_zipper',
        path='a_share_daily_zipper.json',
    )
    sink_zipper['sink.schema'] = 'zipper'
    return {
        'zipper': sink_zipper,
        'factor_csv': file_sink(path='a_share_factor_daily.csv', fmt='csv'),
        'checkpoint': file_sink(path='cdc_checkpoint.json', fmt='json'),
        'watermark': file_sink(path='cdc_watermark.json', fmt='json'),
        'factor_stats': file_sink(path='factor_stats.json', fmt='json'),
        'quality_snapshot': file_sink(path='quality_snapshot.json', fmt='json'),
        'quality_factor': file_sink(path='quality_factor.json', fmt='json'),
    }


def _build_airflow_extract_step(source_mysql: Mapping[str, object]):
    """Build airflow extract step."""
    return extract_step(
        name='extract_mysql_snapshot',
        source=source_mysql,
        outputs=('daily_snapshot',),
        metadata={
            RESOURCE_URI_KEY: str(SQL_RESOURCE_URI),
            SQL_DIALECT_KEY: 'mysql',
            'checkpoint.key': CHECKPOINT_KEY,
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': 'snapshot_checkpoint.json',
        },
    )


def _make_airflow_seed_step(trade_date_default: str):
    """Make airflow seed step."""

    @step(name='seed_mysql_snapshot', outputs=('seed_info',))
    def seed_mysql_snapshot() -> Dict[str, object]:
        """Seed MySQL snapshot."""
        trade_date = _resolve_airflow_trade_date(trade_date_default)
        base_dir, _ = _resolve_artifacts_dir(trade_date)
        checkpoint_path = base_dir / 'snapshot_checkpoint.json'
        mysql_conn = _connect_mysql_from_env()
        prev_rows: List[Row] = []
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

    return seed_mysql_snapshot


def _make_airflow_build_cdc_step(trade_date_default: str):
    """Make airflow build cdc step."""

    @step(name='build_cdc', inputs=('daily_snapshot',), outputs=('cdc_payload',))
    def build_cdc(snapshot: List[Row]) -> Dict[str, object]:
        """Build CDC events."""
        trade_date = _resolve_airflow_trade_date(trade_date_default)
        base_dir, _ = _resolve_artifacts_dir(trade_date)
        checkpoint_path = base_dir / 'snapshot_checkpoint.json'
        store = FileCheckpointStore(str(checkpoint_path))
        prev_payload = store.load(CHECKPOINT_KEY) or {}
        prev_rows = prev_payload.get('rows') or []
        events = _build_cdc_events(prev_rows, snapshot, table=TABLE_NAME)
        normalized = normalize_cdc_events(events)
        store.save(CHECKPOINT_KEY, {'rows': snapshot, 'updated_at': _ts_for(trade_date, 8)})
        zipper_state_path = checkpoint_path.parent / 'zipper_state.json'
        zipper_rows = _load_zipper_state(zipper_state_path)
        if not zipper_rows and prev_rows:
            baseline_events = _build_cdc_events([], prev_rows, table=TABLE_NAME)
            zipper_rows = apply_cdc_events(zipper_rows, baseline_events)
        zipper_rows = apply_cdc_events(zipper_rows, normalized)
        _save_zipper_state(zipper_state_path, zipper_rows, updated_at=_ts_for(trade_date, 9))
        return {
            'events': normalized,
            'checkpoint': build_checkpoint(normalized, table=TABLE_NAME),
            'watermark': build_watermark(normalized, job='a_share_daily', table_name=TABLE_NAME),
            'zipper_rows': zipper_rows,
        }

    return build_cdc


def _make_airflow_compute_factor_step(trade_date_default: str):
    """Make airflow compute factor step."""

    @step(name='compute_factor', inputs=('zipper_expanded',), outputs=('factor_payload',))
    def compute_factor(rows: List[Row]) -> Dict[str, object]:
        """Compute alpha factors."""
        trade_date = _resolve_airflow_trade_date(trade_date_default)
        step_context = build_run_context(
            trade_date=trade_date,
            run_id=f'run_{trade_date}_airflow_detail',
            frequency='1d',
            universe_id='CSI300',
            calendar_id='SSE',
            symbology_id='INTERNAL_V1',
        )
        as_of_ts = as_of_ts_from_context(step_context)
        factor_rows: List[FactorRow] = []
        ddb_error = None
        ddb_session, ddb_enabled = _connect_dolphindb_from_env()
        if ddb_enabled and ddb_session is not None:
            try:
                ddb_result = _run_dolphindb_factor_script(
                    ddb_session,
                    resource_uri=DOS_RESOURCE_URI,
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

    return compute_factor


def _make_airflow_cleanup_step():
    """Make airflow cleanup step."""

    @step(name='cleanup_xcom')
    def cleanup_xcom() -> Dict[str, object]:
        """Cleanup Airflow XCom."""
        return {'removed': 0}

    return cleanup_xcom


def _build_quant_daily_airflow_pipeline(
    *,
    run_context: Optional[RunContext] = None,
) -> PipelineSpec:
    """Build quant daily airflow pipeline."""
    trade_date_default = _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    run_context = run_context or build_run_context(
        trade_date=trade_date_default,
        run_id=f'run_{trade_date_default}_airflow_detail',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )

    seed_mysql_snapshot = _make_airflow_seed_step(trade_date_default)
    source_mysql = _build_quant_daily_source()
    sinks = _build_airflow_sinks()
    extract = _build_airflow_extract_step(source_mysql)
    quality_snapshot = _make_quality_snapshot_step()
    build_cdc = _make_airflow_build_cdc_step(trade_date_default)
    select_events = _make_select_events_step()
    select_checkpoint = _make_select_checkpoint_step()
    select_watermark = _make_select_watermark_step()
    merge_zipper = _make_merge_zipper_step()
    expand_zipper = _make_expand_zipper_step()
    compute_factor = _make_airflow_compute_factor_step(trade_date_default)
    select_factor_rows = _make_select_factor_rows_step()
    quality_factor = _make_quality_factor_step()
    select_factor_stats = _make_select_factor_stats_step()
    cleanup_xcom = _make_airflow_cleanup_step()

    load_zipper = load_step(
        name='load_zipper_ddb',
        inputs=('zipper_expanded',),
        sink=sinks['zipper'],
    )
    load_factor_csv = load_step(
        name='load_factor_csv',
        inputs=('factor_rows',),
        sink=sinks['factor_csv'],
    )
    load_checkpoint = load_step(
        name='load_checkpoint',
        inputs=('cdc_checkpoint',),
        sink=sinks['checkpoint'],
    )
    load_watermark = load_step(
        name='load_watermark',
        inputs=('cdc_watermark',),
        sink=sinks['watermark'],
    )
    load_factor_stats = load_step(
        name='load_factor_stats',
        inputs=('factor_stats',),
        sink=sinks['factor_stats'],
    )
    load_quality_snapshot = load_step(
        name='load_quality_snapshot',
        inputs=('quality_snapshot',),
        sink=sinks['quality_snapshot'],
    )
    load_quality_factor = load_step(
        name='load_quality_factor',
        inputs=('quality_factor',),
        sink=sinks['quality_factor'],
    )

    return (
        pipeline(
            'a_share_daily_factor',
            metadata={
                'partition.granularity': 'day',
                'catalog.owner': 'quant-research',
                'ownership.team': 'quant-platform',
                'pipeline.ir.hash': 'dummy-hash-quant-airflow',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .schedule('@daily')
        .owner('quant-platform')
        .tags('batch', 'cdc', 'pit', 'quant')
        .steps(
            seed_mysql_snapshot,
            extract,
            quality_snapshot,
            build_cdc,
            select_events,
            select_checkpoint,
            select_watermark,
            merge_zipper,
            expand_zipper,
            load_zipper,
            compute_factor,
            select_factor_rows,
            quality_factor,
            select_factor_stats,
            load_factor_csv,
            load_checkpoint,
            load_watermark,
            load_factor_stats,
            load_quality_snapshot,
            load_quality_factor,
            cleanup_xcom,
        )
        .edges(
            ('seed_mysql_snapshot', 'extract_mysql_snapshot'),
            ('load_zipper_ddb', 'compute_factor'),
            ('load_factor_csv', 'cleanup_xcom'),
            ('load_factor_stats', 'cleanup_xcom'),
            ('load_quality_snapshot', 'cleanup_xcom'),
            ('load_quality_factor', 'cleanup_xcom'),
            ('load_checkpoint', 'cleanup_xcom'),
            ('load_watermark', 'cleanup_xcom'),
            ('load_zipper_ddb', 'cleanup_xcom'),
        )
        .build()
    )
