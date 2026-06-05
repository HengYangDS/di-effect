"""Pipeline builder for the memmap storage example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.memmap.steps import memmap_sink_step
from di_effect_data.memmap.steps import memmap_source_step
from di_effect_data.pipeline.dsl.steps import pipeline
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.ingestion._memmap_storage.constants import DEFAULT_TRADE_DATE
from examples.data_platform.ingestion._memmap_storage.constants import INPUT_FILENAME
from examples.data_platform.ingestion._memmap_storage.constants import MEMMAP_DTYPE
from examples.data_platform.ingestion._memmap_storage.constants import MEMMAP_SHAPE
from examples.data_platform.ingestion._memmap_storage.constants import OUTPUT_FILENAME
from examples.data_platform.ingestion._memmap_storage.constants import PIPELINE_NAME
from examples.data_platform.ingestion._memmap_storage.steps import scale_array

# ============================================================================
# Public API
# ============================================================================


def build_memmap_spec(base_dir: Path) -> object:
    """Build the memmap storage pipeline spec."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    input_path = base_dir / INPUT_FILENAME
    output_path = base_dir / OUTPUT_FILENAME

    extract = memmap_source_step(
        name='extract_memmap',
        path=str(input_path),
        dtype=MEMMAP_DTYPE,
        shape=MEMMAP_SHAPE,
        outputs=('raw',),
    )
    load = memmap_sink_step(
        name='load_memmap',
        path=str(output_path),
        dtype=MEMMAP_DTYPE,
        shape=MEMMAP_SHAPE,
        inputs=('scaled',),
    )

    return (
        pipeline(
            PIPELINE_NAME,
            run_context=run_context,
            require_run_context=True,
        )
        .steps(extract, scale_array, load)
        .build()
    )
