"""Pipeline builder for the CDC-to-PIT example."""

# ============================================================================
# Imports
# ============================================================================

from datetime import timedelta
from pathlib import Path

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_adapters.database.sql.keys import SQL_PARAMS
from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.file import file_sink
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.cdc_pit._cdc_to_pit.constants import CDC_TABLE
from examples.data_platform.cdc_pit._cdc_to_pit.constants import CHECKPOINT_FILENAME
from examples.data_platform.cdc_pit._cdc_to_pit.constants import CHECKPOINT_KEY
from examples.data_platform.cdc_pit._cdc_to_pit.constants import DB_FILENAME
from examples.data_platform.cdc_pit._cdc_to_pit.constants import DEFAULT_TRADE_DATE
from examples.data_platform.cdc_pit._cdc_to_pit.constants import PIPELINE_NAME
from examples.data_platform.cdc_pit._cdc_to_pit.constants import RUN_ID
from examples.data_platform.cdc_pit._cdc_to_pit.constants import SINK_DATABASE
from examples.data_platform.cdc_pit._cdc_to_pit.constants import SINK_TABLE
from examples.data_platform.cdc_pit._cdc_to_pit.constants import SQL_RESOURCE_URI
from examples.data_platform.cdc_pit._cdc_to_pit.constants import ZIPPER_FILENAME
from examples.data_platform.cdc_pit._cdc_to_pit.steps import merge_zipper
from examples.data_platform.cdc_pit._cdc_to_pit.steps import select_checkpoint
from examples.data_platform.cdc_pit._cdc_to_pit.steps import select_zipper

# ============================================================================
# Public API
# ============================================================================


def build_cdc_pit_spec(base_dir: Path) -> PipelineSpec:
    """Build the CDC PIT pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(
        trade_date=DEFAULT_TRADE_DATE,
        run_id=RUN_ID,
        frequency="1d",
        universe_id="CSI300",
        calendar_id="SSE",
        symbology_id="INTERNAL_V1",
    )
    start_ts = run_context.as_of.strftime("%Y-%m-%dT%H:%M:%S")
    end_ts = (run_context.as_of + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S")
    source = rdbms_source(
        table=CDC_TABLE,
        database=str(base_dir / DB_FILENAME),
    )
    sink_zipper = dolphindb_sink(
        database=SINK_DATABASE,
        table=SINK_TABLE,
        path=str(base_dir / ZIPPER_FILENAME),
    )
    sink_checkpoint = file_sink(path=str(base_dir / CHECKPOINT_FILENAME), fmt="json")

    extract = extract_step(
        name="extract_cdc",
        source=source,
        outputs=("bars_cdc",),
        metadata={
            RESOURCE_URI: SQL_RESOURCE_URI,
            SQL_DIALECT: "mysql",
            SQL_PARAMS: {"start_ts": start_ts, "end_ts": end_ts},
            "checkpoint.key": CHECKPOINT_KEY,
            "checkpoint.store.type": "file",
            "checkpoint.store.uri": str(base_dir / CHECKPOINT_FILENAME),
        },
    )
    load_zipper = load_step(
        name="load_zipper",
        inputs=("bars_zipper",),
        sink=sink_zipper,
    )
    load_checkpoint = load_step(
        name="load_checkpoint",
        inputs=("cdc_checkpoint",),
        sink=sink_checkpoint,
    )

    return (
        pipeline(
            PIPELINE_NAME,
            metadata={
                "backfill.window": "2026-01-01/2026-01-02",
                "partition.granularity": "day",
                "pipeline.ir.hash": "dummy-hash-cdc-pit",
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
