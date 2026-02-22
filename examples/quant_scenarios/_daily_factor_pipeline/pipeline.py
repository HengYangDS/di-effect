"""Pipeline builders for the quant daily factor example.

Responsibility: Build pipeline specs and IO wiring for the quant daily example.
Usage: Imported by orchestration and E2E example modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_data.cdc.checkpoint import build_checkpoint
from di_effect_data.cdc.checkpoint import build_watermark
from di_effect_data.cdc.events import normalize_cdc_events
from di_effect_data.cdc.zipper import apply_cdc_events
from di_effect_data.checkpoints import FileCheckpointStore
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_data.runtime import RunContext
from di_effect_dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_dataeng.io_connectors.registry import register_file_io
from di_effect_dataeng.io_connectors.registry import register_rdbms_io
from examples.solutions.data_platform._shared._io_utils import write_json
from examples.solutions.data_platform._shared._run_context_utils import as_of_ts_from_context
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

from examples.quant_scenarios._daily_factor_pipeline.constants import CHECKPOINT_KEY
from examples.quant_scenarios._daily_factor_pipeline.constants import SQL_PATH
from examples.quant_scenarios._daily_factor_pipeline.constants import TABLE_NAME
from examples.quant_scenarios._daily_factor_pipeline.factors import _compute_factors
from examples.quant_scenarios._daily_factor_pipeline.factors import _quality_factor_report
from examples.quant_scenarios._daily_factor_pipeline.factors import _quality_snapshot_report
from examples.quant_scenarios._daily_factor_pipeline.mysql import _MySQLExecutor
from examples.quant_scenarios._daily_factor_pipeline.runtime import _ts_for
from examples.quant_scenarios._daily_factor_pipeline.snapshot import _build_cdc_events
from examples.quant_scenarios._daily_factor_pipeline.types import Event
from examples.quant_scenarios._daily_factor_pipeline.types import FactorRow
from examples.quant_scenarios._daily_factor_pipeline.types import Row
from examples.quant_scenarios._daily_factor_pipeline.zipper import _expand_zipper_rows
from examples.quant_scenarios._daily_factor_pipeline.zipper import _load_zipper_state
from examples.quant_scenarios._daily_factor_pipeline.zipper import _save_zipper_state
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _write_dolphindb

# ============================================================================
# Helpers
# ============================================================================


def _build_io_manager(
    *,
    mysql_conn,
    ddb_session,
    base_dir: Path,
    ddb_enabled: bool,
) -> IOManager:
    """Build io manager."""
    manager = IOManager()

    def _write_dolphin(meta: Mapping[str, object], rows: List[Row]) -> int:
        mode = str(meta.get('sink.mode') or '').lower()
        if not ddb_enabled or ddb_session is None or mode == 'defer':
            path = base_dir / f'{meta.get("sink.table", "ddb")}.json'
            write_json(path, rows)
            return len(rows)
        return _write_dolphindb(
            meta,
            rows,
            session=ddb_session,
            table_name=str(meta.get('sink.table')),
            database=str(meta.get('sink.database')),
        )

    executor = _MySQLExecutor(mysql_conn) if mysql_conn is not None else None
    register_rdbms_io(manager, executor=executor)
    register_file_io(manager)
    register_dolphindb_io(manager, writer=_write_dolphin)
    return manager


def _build_quant_daily_source() -> Mapping[str, object]:
    """Build source spec."""
    source_mysql = rdbms_source(table=TABLE_NAME)
    source_mysql['pk'] = {TABLE_NAME: ['trade_date', 'symbol']}
    return source_mysql


def _build_quant_daily_sinks(checkpoint_path: Path) -> Dict[str, object]:
    sink_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_zipper',
        path=str(checkpoint_path.parent / 'a_share_daily_zipper.json'),
    )
    sink_zipper['sink.schema'] = 'zipper'
    sink_factor_ddb = dolphindb_sink(
        database='dfs://factor',
        table='a_share_factor_daily',
        path=str(checkpoint_path.parent / 'a_share_factor_daily.json'),
        mode='defer',
    )
    sink_factor_ddb['sink.schema'] = 'factor'
    sink_factor_csv = file_sink(
        path=str(checkpoint_path.parent / 'a_share_factor_daily.csv'),
        fmt='csv',
    )
    sink_checkpoint = file_sink(
        path=str(checkpoint_path.parent / 'cdc_checkpoint.json'),
        fmt='json',
    )
    sink_watermark = file_sink(
        path=str(checkpoint_path.parent / 'cdc_watermark.json'),
        fmt='json',
    )
    sink_factor_stats = file_sink(
        path=str(checkpoint_path.parent / 'factor_stats.json'),
        fmt='json',
    )
    sink_quality_snapshot = file_sink(
        path=str(checkpoint_path.parent / 'quality_snapshot.json'),
        fmt='json',
    )
    sink_quality_factor = file_sink(
        path=str(checkpoint_path.parent / 'quality_factor.json'),
        fmt='json',
    )
    return {
        'zipper': sink_zipper,
        'factor_ddb': sink_factor_ddb,
        'factor_csv': sink_factor_csv,
        'checkpoint': sink_checkpoint,
        'watermark': sink_watermark,
        'factor_stats': sink_factor_stats,
        'quality_snapshot': sink_quality_snapshot,
        'quality_factor': sink_quality_factor,
    }


def _build_quant_daily_extract_step(source_mysql: Mapping[str, object], checkpoint_path: Path):
    return extract_step(
        name='extract_mysql_snapshot',
        source=source_mysql,
        outputs=('daily_snapshot',),
        metadata={
            'sql.path': str(SQL_PATH),
            'sql.dialect': 'mysql',
            'checkpoint.key': CHECKPOINT_KEY,
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(checkpoint_path),
        },
    )


def _make_quality_snapshot_step():
    @step(name='quality_snapshot', inputs=('daily_snapshot',), outputs=('quality_snapshot',))
    def quality_snapshot(rows: List[Row]) -> Dict[str, object]:
        return _quality_snapshot_report(rows)

    return quality_snapshot


def _make_build_cdc_step(*, checkpoint_path: Path, trade_date: str):
    @step(name='build_cdc', inputs=('daily_snapshot',), outputs=('cdc_payload',))
    def build_cdc(snapshot: List[Row]) -> Dict[str, object]:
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


def _make_select_events_step():
    @step(name='select_events', inputs=('cdc_payload',), outputs=('cdc_events',))
    def select_events(payload: Mapping[str, object]) -> List[Event]:
        return list(payload.get('events') or [])

    return select_events


def _make_select_checkpoint_step():
    @step(name='select_checkpoint', inputs=('cdc_payload',), outputs=('cdc_checkpoint',))
    def select_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
        return dict(payload.get('checkpoint') or {})

    return select_checkpoint


def _make_select_watermark_step():
    @step(name='select_watermark', inputs=('cdc_payload',), outputs=('cdc_watermark',))
    def select_watermark(payload: Mapping[str, object]) -> Dict[str, object]:
        return dict(payload.get('watermark') or {})

    return select_watermark


def _make_merge_zipper_step():
    @step(name='merge_zipper', inputs=('cdc_payload',), outputs=('zipper_rows',))
    def merge_zipper(payload: Mapping[str, object]) -> List[Row]:
        return list(payload.get('zipper_rows') or [])

    return merge_zipper


def _make_expand_zipper_step():
    @step(name='expand_zipper', inputs=('zipper_rows',), outputs=('zipper_expanded',))
    def expand_zipper(rows: List[Row]) -> List[Row]:
        return _expand_zipper_rows(rows)

    return expand_zipper


def _make_compute_factor_step(*, run_context: RunContext, trade_date: str):
    @step(name='compute_factor', inputs=('zipper_expanded',), outputs=('factor_payload',))
    def compute_factor(rows: List[Row]) -> Dict[str, object]:
        as_of_ts = as_of_ts_from_context(run_context)
        return _compute_factors(rows, trade_date=trade_date, as_of_ts=as_of_ts)

    return compute_factor


def _make_select_factor_rows_step():
    @step(name='select_factor_rows', inputs=('factor_payload',), outputs=('factor_rows',))
    def select_factor_rows(payload: Mapping[str, object]) -> List[FactorRow]:
        return list(payload.get('rows') or [])

    return select_factor_rows


def _make_quality_factor_step():
    @step(name='quality_factor', inputs=('factor_rows',), outputs=('quality_factor',))
    def quality_factor(rows: List[FactorRow]) -> Dict[str, object]:
        return _quality_factor_report(rows)

    return quality_factor


def _make_select_factor_stats_step():
    @step(name='select_factor_stats', inputs=('factor_payload',), outputs=('factor_stats',))
    def select_factor_stats(payload: Mapping[str, object]) -> Dict[str, object]:
        return dict(payload.get('stats') or {})

    return select_factor_stats


def _build_quant_daily_load_steps(sinks: Mapping[str, object]) -> Dict[str, object]:
    return {
        'zipper': load_step(
            name='load_zipper_ddb', inputs=('zipper_expanded',), sink=sinks['zipper']
        ),
        'factor_ddb': load_step(
            name='load_factor_ddb', inputs=('factor_rows',), sink=sinks['factor_ddb']
        ),
        'factor_csv': load_step(
            name='load_factor_csv', inputs=('factor_rows',), sink=sinks['factor_csv']
        ),
        'checkpoint': load_step(
            name='load_checkpoint', inputs=('cdc_checkpoint',), sink=sinks['checkpoint']
        ),
        'watermark': load_step(
            name='load_watermark', inputs=('cdc_watermark',), sink=sinks['watermark']
        ),
        'factor_stats': load_step(
            name='load_factor_stats', inputs=('factor_stats',), sink=sinks['factor_stats']
        ),
        'quality_snapshot': load_step(
            name='load_quality_snapshot',
            inputs=('quality_snapshot',),
            sink=sinks['quality_snapshot'],
        ),
        'quality_factor': load_step(
            name='load_quality_factor',
            inputs=('quality_factor',),
            sink=sinks['quality_factor'],
        ),
    }


# Pipeline Builders


def _build_quant_daily_pipeline(
    *,
    checkpoint_path: Path,
    trade_date: str,
    run_context: Optional[RunContext] = None,
) -> PipelineSpec:
    run_context = run_context or build_run_context(
        trade_date=trade_date,
        run_id=f'run_{trade_date}_e2e',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    source_mysql = _build_quant_daily_source()
    sinks = _build_quant_daily_sinks(checkpoint_path)
    extract = _build_quant_daily_extract_step(source_mysql, checkpoint_path)
    quality_snapshot = _make_quality_snapshot_step()
    build_cdc = _make_build_cdc_step(checkpoint_path=checkpoint_path, trade_date=trade_date)
    select_events = _make_select_events_step()
    select_checkpoint = _make_select_checkpoint_step()
    select_watermark = _make_select_watermark_step()
    merge_zipper = _make_merge_zipper_step()
    expand_zipper = _make_expand_zipper_step()
    compute_factor = _make_compute_factor_step(run_context=run_context, trade_date=trade_date)
    select_factor_rows = _make_select_factor_rows_step()
    quality_factor = _make_quality_factor_step()
    select_factor_stats = _make_select_factor_stats_step()
    load_steps = _build_quant_daily_load_steps(sinks)

    return (
        pipeline(
            'a_share_daily_e2e',
            metadata={
                'partition.granularity': 'day',
                'backfill.window': f'{trade_date}/{trade_date}',
                'catalog.owner': 'quant-research',
                'ownership.team': 'quant-platform',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .schedule('@daily')
        .owner('quant-platform')
        .tags('batch', 'cdc', 'pit', 'quant')
        .steps(
            extract,
            quality_snapshot,
            build_cdc,
            select_events,
            select_checkpoint,
            select_watermark,
            merge_zipper,
            expand_zipper,
            compute_factor,
            select_factor_rows,
            quality_factor,
            select_factor_stats,
            load_steps['zipper'],
            load_steps['factor_ddb'],
            load_steps['factor_csv'],
            load_steps['checkpoint'],
            load_steps['watermark'],
            load_steps['factor_stats'],
            load_steps['quality_snapshot'],
            load_steps['quality_factor'],
        )
        .build()
    )


def _build_quant_daily_cdc_pipeline(
    *,
    checkpoint_path: Path,
    trade_date: str,
    run_context: Optional[RunContext] = None,
) -> PipelineSpec:
    run_context = run_context or build_run_context(
        trade_date=trade_date,
        run_id=f'run_{trade_date}_cdc',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    source_mysql = rdbms_source(table=TABLE_NAME)
    source_mysql['pk'] = {TABLE_NAME: ['trade_date', 'symbol']}
    sink_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_zipper',
        path=str(checkpoint_path.parent / 'a_share_daily_zipper.json'),
    )
    sink_zipper['sink.schema'] = 'zipper'
    sink_checkpoint = file_sink(
        path=str(checkpoint_path.parent / 'cdc_checkpoint.json'),
        fmt='json',
    )
    sink_watermark = file_sink(
        path=str(checkpoint_path.parent / 'cdc_watermark.json'),
        fmt='json',
    )

    extract = extract_step(
        name='extract_mysql_snapshot',
        source=source_mysql,
        outputs=('daily_snapshot',),
        metadata={
            'sql.path': str(SQL_PATH),
            'sql.dialect': 'mysql',
            'checkpoint.key': CHECKPOINT_KEY,
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(checkpoint_path),
        },
    )

    build_cdc = _make_build_cdc_step(checkpoint_path=checkpoint_path, trade_date=trade_date)
    select_events = _make_select_events_step()
    select_checkpoint = _make_select_checkpoint_step()
    select_watermark = _make_select_watermark_step()
    merge_zipper = _make_merge_zipper_step()
    expand_zipper = _make_expand_zipper_step()

    load_zipper = load_step(
        name='load_zipper_ddb',
        inputs=('zipper_expanded',),
        sink=sink_zipper,
    )
    load_checkpoint = load_step(
        name='load_checkpoint',
        inputs=('cdc_checkpoint',),
        sink=sink_checkpoint,
    )
    load_watermark = load_step(
        name='load_watermark',
        inputs=('cdc_watermark',),
        sink=sink_watermark,
    )

    return (
        pipeline(
            'a_share_daily_cdc_pit',
            metadata={
                'partition.granularity': 'day',
                'backfill.window': f'{trade_date}/{trade_date}',
                'catalog.owner': 'quant-research',
                'ownership.team': 'quant-platform',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .schedule('@daily')
        .owner('quant-platform')
        .tags('batch', 'cdc', 'pit')
        .steps(
            extract,
            build_cdc,
            select_events,
            select_checkpoint,
            select_watermark,
            merge_zipper,
            expand_zipper,
            load_zipper,
            load_checkpoint,
            load_watermark,
        )
        .build()
    )


