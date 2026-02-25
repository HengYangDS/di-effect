"""Pipeline builder for the CDC-to-PIT example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_db.sql_builder import build_select_sql
from examples.cdc_and_pit._cdc_to_pit.constants import CDC_TABLE
from examples.cdc_and_pit._cdc_to_pit.constants import CHECKPOINT_FILENAME
from examples.cdc_and_pit._cdc_to_pit.constants import CHECKPOINT_KEY
from examples.cdc_and_pit._cdc_to_pit.constants import DB_FILENAME
from examples.cdc_and_pit._cdc_to_pit.constants import DEFAULT_TRADE_DATE
from examples.cdc_and_pit._cdc_to_pit.constants import PIPELINE_NAME
from examples.cdc_and_pit._cdc_to_pit.constants import RUN_ID
from examples.cdc_and_pit._cdc_to_pit.constants import SINK_DATABASE
from examples.cdc_and_pit._cdc_to_pit.constants import SINK_TABLE
from examples.cdc_and_pit._cdc_to_pit.constants import SQL_FILENAME
from examples.cdc_and_pit._cdc_to_pit.constants import ZIPPER_FILENAME
from examples.cdc_and_pit._cdc_to_pit.steps import merge_zipper
from examples.cdc_and_pit._cdc_to_pit.steps import select_checkpoint
from examples.cdc_and_pit._cdc_to_pit.steps import select_zipper
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Public API
# ============================================================================


def build_cdc_pit_poc(base_dir: Path) -> PipelineSpec:
    """Build the CDC PIT pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(
        trade_date=DEFAULT_TRADE_DATE,
        run_id=RUN_ID,
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    sql_path = base_dir / SQL_FILENAME
    sql_path.write_text(
        build_select_sql(CDC_TABLE, ['*']),
        encoding='utf-8',
    )
    source = rdbms_source(
        table=CDC_TABLE,
        database=str(base_dir / DB_FILENAME),
    )
    sink_zipper = dolphindb_sink(
        database=SINK_DATABASE,
        table=SINK_TABLE,
        path=str(base_dir / ZIPPER_FILENAME),
    )
    sink_checkpoint = file_sink(path=str(base_dir / CHECKPOINT_FILENAME), fmt='json')

    extract = extract_step(
        name='extract_cdc',
        source=source,
        outputs=('bars_cdc',),
        metadata={
            RESOURCE_URI: str(sql_path),
            SQL_DIALECT: 'mysql',
            'checkpoint.key': CHECKPOINT_KEY,
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(base_dir / CHECKPOINT_FILENAME),
        },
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

    return (
        pipeline(
            PIPELINE_NAME,
            metadata={
                'backfill.window': '2026-01-01/2026-01-02',
                'partition.granularity': 'day',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(
            extract,
            merge_zipper,
            select_zipper,
            select_checkpoint,
            load_zipper,
            load_checkpoint,
        )
        .build()
    )
