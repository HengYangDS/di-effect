"""Pipeline builder for the tick snapshot example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.io.spec.file import file_sink
from di_effect_data.io.spec.file import file_source
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.quant._tick_snapshot.constants import DEFAULT_TRADE_DATE
from examples.data_platform.quant._tick_snapshot.constants import FEATURES_FILENAME
from examples.data_platform.quant._tick_snapshot.constants import OUTPUT_DIRNAME
from examples.data_platform.quant._tick_snapshot.constants import PIPELINE_NAME
from examples.data_platform.quant._tick_snapshot.constants import SNAPSHOTS_FILENAME
from examples.data_platform.quant._tick_snapshot.constants import TICKS_FILENAME
from examples.data_platform.quant._tick_snapshot.steps import compute_micro_features

# ============================================================================
# Public API
# ============================================================================


def build_a_share_tick_snapshot_spec(base_dir: Path) -> PipelineSpec:
    """Build the tick snapshot pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE, frequency='tick')
    tick_source = file_source(path=str(base_dir / TICKS_FILENAME), fmt='jsonl')
    snapshot_source = file_source(path=str(base_dir / SNAPSHOTS_FILENAME), fmt='jsonl')
    output_dir = base_dir / OUTPUT_DIRNAME
    output_dir.mkdir(parents=True, exist_ok=True)

    ticks = extract_step(
        name='extract_ticks',
        source=tick_source,
        outputs=('ticks',),
    )
    snapshots = extract_step(
        name='extract_snapshots',
        source=snapshot_source,
        outputs=('snapshots',),
    )
    sink = load_step(
        name='load_micro_features',
        inputs=('micro_features',),
        sink=file_sink(path=str(output_dir / FEATURES_FILENAME), fmt='csv'),
    )

    builder = pipeline(
        PIPELINE_NAME,
        run_context=run_context,
        require_run_context=True,
    ).steps(ticks, snapshots, compute_micro_features, sink)
    return builder.build()
