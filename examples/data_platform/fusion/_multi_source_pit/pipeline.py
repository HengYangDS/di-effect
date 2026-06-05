"""Pipeline builder for the multi-source PIT example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.file import file_sink
from di_effect_data.io.spec.file import file_source
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.fusion._multi_source_pit.constants import CHECKPOINT_FILENAME
from examples.data_platform.fusion._multi_source_pit.constants import CSV_FILENAME
from examples.data_platform.fusion._multi_source_pit.constants import DB_FILENAME
from examples.data_platform.fusion._multi_source_pit.constants import DEFAULT_TRADE_DATE
from examples.data_platform.fusion._multi_source_pit.constants import METRICS_FILENAME
from examples.data_platform.fusion._multi_source_pit.constants import PIPELINE_NAME
from examples.data_platform.fusion._multi_source_pit.constants import RUN_ID
from examples.data_platform.fusion._multi_source_pit.constants import SINK_DATABASE
from examples.data_platform.fusion._multi_source_pit.constants import SINK_TABLE
from examples.data_platform.fusion._multi_source_pit.constants import SQL_RESOURCE_URI
from examples.data_platform.fusion._multi_source_pit.constants import ZIPPER_FILENAME
from examples.data_platform.fusion._multi_source_pit.steps import merge_zipper
from examples.data_platform.fusion._multi_source_pit.steps import normalize_events
from examples.data_platform.fusion._multi_source_pit.steps import select_checkpoint
from examples.data_platform.fusion._multi_source_pit.steps import select_events
from examples.data_platform.fusion._multi_source_pit.steps import select_metrics
from examples.data_platform.fusion._multi_source_pit.steps import select_zipper

# ============================================================================
# Public API
# ============================================================================


def build_multi_source_pit_spec(base_dir: Path) -> PipelineSpec:
    """Build the multi-source PIT pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(
        trade_date=DEFAULT_TRADE_DATE,
        run_id=RUN_ID,
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    source_rdbms = rdbms_source(
        table='daily_bars',
        database=str(base_dir / DB_FILENAME),
    )
    source_csv = file_source(
        path=str(base_dir / CSV_FILENAME),
        fmt='csv',
        params={'infer_types': True},
    )
    sink_zipper = dolphindb_sink(
        database=SINK_DATABASE,
        table=SINK_TABLE,
        path=str(base_dir / ZIPPER_FILENAME),
    )
    sink_checkpoint = file_sink(path=str(base_dir / CHECKPOINT_FILENAME), fmt='json')
    sink_metrics = file_sink(path=str(base_dir / METRICS_FILENAME), fmt='json')

    extract_rdbms = extract_step(
        name='extract_rdbms',
        source=source_rdbms,
        outputs=('bars_rdbms',),
        metadata={RESOURCE_URI: SQL_RESOURCE_URI, SQL_DIALECT: 'mysql'},
    )
    extract_csv = extract_step(
        name='extract_csv',
        source=source_csv,
        outputs=('bars_csv',),
    )
    load_zipper = load_step(
        name='load_zipper',
        inputs=('bars_zipper',),
        sink=sink_zipper,
    )
    load_checkpoint = load_step(
        name='load_checkpoint',
        inputs=('cdc_checkpoint',),
        sink=sink_checkpoint,
    )
    load_metrics = load_step(
        name='load_metrics',
        inputs=('cdc_metrics',),
        sink=sink_metrics,
    )

    return (
        pipeline(
            PIPELINE_NAME,
            metadata={
                'backfill.window': '2026-01-01/2026-01-02',
                'partition.granularity': 'day',
                'pipeline.ir.hash': 'dummy-hash-multi-pit',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(
            extract_rdbms,
            extract_csv,
            normalize_events,
            select_events,
            select_metrics,
            merge_zipper,
            select_zipper,
            select_checkpoint,
            load_zipper,
            load_checkpoint,
            load_metrics,
        )
        .build()
    )
