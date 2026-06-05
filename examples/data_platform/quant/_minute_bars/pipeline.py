"""Pipeline builder for the minute bar example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.file import file_sink
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.quant._minute_bars.constants import DB_FILENAME
from examples.data_platform.quant._minute_bars.constants import DEFAULT_TRADE_DATE
from examples.data_platform.quant._minute_bars.constants import FEATURE_CSV_NAME
from examples.data_platform.quant._minute_bars.constants import OUTPUT_DIRNAME
from examples.data_platform.quant._minute_bars.constants import PIPELINE_NAME
from examples.data_platform.quant._minute_bars.steps import compute_minute_features

# ============================================================================
# Public API
# ============================================================================


def build_a_share_minute_spec(base_dir: Path) -> PipelineSpec:
    """Build the minute-feature pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE, frequency='1m')
    output_dir = base_dir / OUTPUT_DIRNAME
    output_dir.mkdir(parents=True, exist_ok=True)

    minute_bars = extract_step(
        name='extract_minute_bars',
        source=rdbms_source(table='minute_bars', database=str(base_dir / DB_FILENAME)),
        outputs=('minute_bars',),
    )
    features_csv = load_step(
        name='load_minute_features',
        inputs=('minute_features',),
        sink=file_sink(path=str(output_dir / FEATURE_CSV_NAME), fmt='csv'),
    )

    builder = pipeline(
        PIPELINE_NAME,
        run_context=run_context,
        require_run_context=True,
    ).steps(minute_bars, compute_minute_features, features_csv)
    return builder.build()
