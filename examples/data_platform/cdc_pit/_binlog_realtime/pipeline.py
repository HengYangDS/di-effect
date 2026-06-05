"""Pipeline builder for the binlog CDC PIT example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.file import file_sink
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._artifact_io import write_jsonl
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.cdc_pit._binlog_realtime.events import _build_binlog_events
from examples.data_platform.cdc_pit._binlog_realtime.steps import _merge_daily_bars_zipper
from examples.data_platform.cdc_pit._binlog_realtime.steps import _merge_fundamentals_zipper
from examples.data_platform.cdc_pit._binlog_realtime.steps import _route_events
from examples.data_platform.cdc_pit._binlog_realtime.steps import _select_daily_bars_checkpoint
from examples.data_platform.cdc_pit._binlog_realtime.steps import _select_daily_bars_zipper
from examples.data_platform.cdc_pit._binlog_realtime.steps import _select_fundamentals_checkpoint
from examples.data_platform.cdc_pit._binlog_realtime.steps import _select_fundamentals_zipper
from examples.data_platform.cdc_pit._binlog_realtime.steps import _select_metrics
from examples.data_platform.cdc_pit._binlog_realtime.steps import _select_stream_checkpoint

# ============================================================================
# Types and Constants
# ============================================================================

RUN_CONTEXT: dict[str, str] = {
    'trade_date': '2026-01-02',
    'run_id': 'run_2026-01-02_binlog',
    'frequency': '1d',
    'universe_id': 'CSI300',
    'calendar_id': 'SSE',
    'symbology_id': 'INTERNAL_V1',
}
PIPELINE_NAME = 'a_share_binlog_cdc_pit'
PIPELINE_METADATA = {
    'backfill.window': '2026-01-01/2026-01-02',
    'partition.granularity': 'day',
    'pipeline.ir.hash': 'dummy-hash-binlog-pit',
}
BINLOG_SOURCE_DATABASE = 'market_ods'
BINLOG_SOURCE_PK = {'daily_bars': 'bar_id', 'fundamentals': 'report_id'}
BINLOG_SOURCE_TABLE = 'daily_bars,fundamentals'
BINLOG_SOURCE_SERVER_ID = 11

# ============================================================================
# Public API
# ============================================================================


def build_binlog_cdc_spec(base_dir: Path) -> PipelineSpec:
    """Build the binlog CDC PIT pipeline spec rooted at the provided base directory."""
    return _build_binlog_cdc_spec(base_dir)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_binlog_cdc_spec(base_dir: Path) -> PipelineSpec:
    """Build the binlog CDC pipeline spec."""
    run_context = build_run_context(**RUN_CONTEXT)
    binlog_path = base_dir / 'binlog.jsonl'
    write_jsonl(binlog_path, _build_binlog_events())
    source = {
        'source.type': 'binlog',
        'source.path': str(binlog_path),
        'source.format': 'binlog-jsonl',
        'source.mysql.database': BINLOG_SOURCE_DATABASE,
        'source.mysql.server_id': BINLOG_SOURCE_SERVER_ID,
        'source.mysql.table': BINLOG_SOURCE_TABLE,
        'source.pk': BINLOG_SOURCE_PK,
    }
    sink_bars_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_bars_zipper',
        path=str(base_dir / 'a_share_daily_bars_zipper.json'),
    )
    sink_fundamentals_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_fundamentals_zipper',
        path=str(base_dir / 'a_share_fundamentals_zipper.json'),
    )
    sink_bars_checkpoint = file_sink(
        path=str(base_dir / 'cdc_checkpoint_daily_bars.json'),
        fmt='json',
    )
    sink_fundamentals_checkpoint = file_sink(
        path=str(base_dir / 'cdc_checkpoint_fundamentals.json'),
        fmt='json',
    )
    sink_stream_checkpoint = file_sink(
        path=str(base_dir / 'cdc_checkpoint_stream.json'),
        fmt='json',
    )
    sink_metrics = file_sink(path=str(base_dir / 'cdc_metrics.json'), fmt='json')

    extract = extract_step(
        name='extract_binlog',
        source=source,
        outputs=('cdc_events',),
        metadata={
            'checkpoint.key': 'a_share_daily_bars:binlog',
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(base_dir / 'cdc_checkpoint_daily_bars.json'),
        },
    )
    load_bars_zipper = load_step(
        name='load_daily_bars_zipper',
        inputs=('daily_bars_zipper',),
        sink=sink_bars_zipper,
    )
    load_fundamentals_zipper = load_step(
        name='load_fundamentals_zipper',
        inputs=('fundamentals_zipper',),
        sink=sink_fundamentals_zipper,
    )
    load_bars_checkpoint = load_step(
        name='load_daily_bars_checkpoint',
        inputs=('daily_bars_checkpoint',),
        sink=sink_bars_checkpoint,
    )
    load_fundamentals_checkpoint = load_step(
        name='load_fundamentals_checkpoint',
        inputs=('fundamentals_checkpoint',),
        sink=sink_fundamentals_checkpoint,
    )
    load_stream_checkpoint = load_step(
        name='load_stream_checkpoint',
        inputs=('stream_checkpoint',),
        sink=sink_stream_checkpoint,
    )
    load_metrics = load_step(
        name='load_metrics',
        inputs=('cdc_metrics',),
        sink=sink_metrics,
    )

    return (
        pipeline(
            PIPELINE_NAME,
            metadata=PIPELINE_METADATA,
            run_context=run_context,
            require_run_context=True,
        )
        .steps(
            extract,
            _route_events,
            _merge_daily_bars_zipper,
            _merge_fundamentals_zipper,
            _select_daily_bars_zipper,
            _select_daily_bars_checkpoint,
            _select_fundamentals_zipper,
            _select_fundamentals_checkpoint,
            _select_metrics,
            _select_stream_checkpoint,
            load_bars_zipper,
            load_fundamentals_zipper,
            load_bars_checkpoint,
            load_fundamentals_checkpoint,
            load_stream_checkpoint,
            load_metrics,
        )
        .build()
    )
