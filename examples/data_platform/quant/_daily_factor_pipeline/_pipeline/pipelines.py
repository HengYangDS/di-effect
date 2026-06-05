"""Pipeline builders for the quant daily factor example."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_adapters.database.sql.keys import SQL_DIALECT as SQL_DIALECT_KEY
from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.file import file_sink
from di_effect_data.metadata.keys.resource import RESOURCE_URI as RESOURCE_URI_KEY
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.runtime.context import RunContext
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.quant._daily_factor_pipeline._pipeline.sources import (
    _build_quant_daily_extract_step,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.sources import (
    _build_quant_daily_sinks,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.sources import (
    _build_quant_daily_source,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import _make_build_cdc_step
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import (
    _make_compute_factor_step,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import (
    _make_expand_zipper_step,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import (
    _make_merge_zipper_step,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import (
    _make_quality_factor_step,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import (
    _make_quality_snapshot_step,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import (
    _make_select_checkpoint_step,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import (
    _make_select_events_step,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import (
    _make_select_factor_rows_step,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import (
    _make_select_factor_stats_step,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.steps import (
    _make_select_watermark_step,
)
from examples.data_platform.quant._daily_factor_pipeline.constants import CATALOG_OWNER
from examples.data_platform.quant._daily_factor_pipeline.constants import CHECKPOINT_KEY
from examples.data_platform.quant._daily_factor_pipeline.constants import OWNERSHIP_TEAM
from examples.data_platform.quant._daily_factor_pipeline.constants import SQL_RESOURCE_URI
from examples.data_platform.quant._daily_factor_pipeline.constants import TABLE_NAME

# ============================================================================
# Private Helpers
# ============================================================================


def _build_quant_daily_load_steps(sinks: Mapping[str, object]) -> dict[str, object]:
    """Build quant daily load steps."""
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


def _build_quant_daily_pipeline(
    *,
    checkpoint_path: Path,
    trade_date: str,
    run_context: RunContext | None = None,
) -> PipelineSpec:
    """Build quant daily pipeline."""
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
                'catalog.owner': CATALOG_OWNER,
                'ownership.team': OWNERSHIP_TEAM,
            },
            run_context=run_context,
            require_run_context=True,
        )
        .schedule('@daily')
        .owner(OWNERSHIP_TEAM)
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
    run_context: RunContext | None = None,
) -> PipelineSpec:
    """Build quant daily cdc pipeline."""
    run_context = run_context or build_run_context(
        trade_date=trade_date,
        run_id=f'run_{trade_date}_cdc',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    source_mysql = rdbms_source(table=TABLE_NAME)
    source_mysql['source.pk'] = {TABLE_NAME: ['trade_date', 'symbol']}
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
            RESOURCE_URI_KEY: str(SQL_RESOURCE_URI),
            SQL_DIALECT_KEY: 'mysql',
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
                'catalog.owner': CATALOG_OWNER,
                'ownership.team': OWNERSHIP_TEAM,
            },
            run_context=run_context,
            require_run_context=True,
        )
        .schedule('@daily')
        .owner(OWNERSHIP_TEAM)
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
