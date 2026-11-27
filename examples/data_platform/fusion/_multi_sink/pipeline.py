"""Pipeline builder for the multi-sink example."""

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
from examples.data_platform.fusion._multi_sink.constants import DEFAULT_TRADE_DATE
from examples.data_platform.fusion._multi_sink.constants import FEATURES_CSV_FILENAME
from examples.data_platform.fusion._multi_sink.constants import FEATURES_JSON_FILENAME
from examples.data_platform.fusion._multi_sink.constants import PIPELINE_NAME
from examples.data_platform.fusion._multi_sink.constants import SOURCE_FILENAME
from examples.data_platform.fusion._multi_sink.steps import transform_bars

# ============================================================================
# Public API
# ============================================================================


def build_multi_sink_spec(base_dir: Path) -> PipelineSpec:
    """Build the multi-sink pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    source = file_source(
        path=str(base_dir / SOURCE_FILENAME),
        fmt="csv",
        params={"infer_types": True},
    )
    sink_csv = file_sink(path=str(base_dir / FEATURES_CSV_FILENAME), fmt="csv")
    sink_json = file_sink(path=str(base_dir / FEATURES_JSON_FILENAME), fmt="json")

    extract = extract_step(
        name="extract_bars",
        source=source,
        outputs=("bars_raw",),
    )
    load_csv = load_step(
        name="load_csv",
        inputs=("bars_features",),
        sink=sink_csv,
    )
    load_json = load_step(
        name="load_json",
        inputs=("bars_features",),
        sink=sink_json,
    )

    builder = pipeline(
        PIPELINE_NAME,
        run_context=run_context,
        require_run_context=True,
        metadata={"pipeline.ir.hash": "dummy-hash-for-multi-sink"},
    ).steps(extract, transform_bars, load_csv, load_json)
    return builder.build()
