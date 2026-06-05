"""Pipeline builder for the DolphinDB memmap example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.io.spec.database.dolphindb.source import dolphindb_source
from di_effect_data.memmap.steps import memmap_sink_step
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import pipeline
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.ingestion._dolphindb_timeseries.constants import DEFAULT_TRADE_DATE
from examples.data_platform.ingestion._dolphindb_timeseries.constants import MANIFEST_NAME
from examples.data_platform.ingestion._dolphindb_timeseries.constants import MEMMAP_DIRNAME
from examples.data_platform.ingestion._dolphindb_timeseries.constants import MEMMAP_DTYPE
from examples.data_platform.ingestion._dolphindb_timeseries.constants import MEMMAP_FILES
from examples.data_platform.ingestion._dolphindb_timeseries.constants import MEMMAP_SHAPE
from examples.data_platform.ingestion._dolphindb_timeseries.constants import PIPELINE_NAME
from examples.data_platform.ingestion._dolphindb_timeseries.constants import (
    READ_FACTORS_RESOURCE_URI,
)
from examples.data_platform.ingestion._dolphindb_timeseries.steps import scale_factors

# ============================================================================
# Public API
# ============================================================================


def build_dolphindb_memmap_spec(base_dir: Path) -> object:
    """Build the DolphinDB memmap pipeline spec."""
    dir_path = base_dir / MEMMAP_DIRNAME
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)

    extract = extract_step(
        name='extract_ddb',
        source=dolphindb_source(
            resource_uri=READ_FACTORS_RESOURCE_URI,
            target_table='factor_snapshot',
            database='dfs://warehouse',
            ddb_params={'as_of': DEFAULT_TRADE_DATE},
        ),
        outputs=('factors_raw',),
    )
    load = memmap_sink_step(
        name='load_memmap_dir',
        path=str(dir_path),
        dtype=MEMMAP_DTYPE,
        shape=MEMMAP_SHAPE,
        inputs=('factors_scaled',),
        layout='dir',
        shard_rows=MEMMAP_SHAPE[0],
        files=MEMMAP_FILES,
        manifest=MANIFEST_NAME,
    )

    return (
        pipeline(
            PIPELINE_NAME,
            run_context=run_context,
            require_run_context=True,
        )
        .steps(extract, scale_factors, load)
        .build()
    )
