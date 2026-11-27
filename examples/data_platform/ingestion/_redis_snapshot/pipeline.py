"""Pipeline builder for the Redis snapshot example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.io.spec.file import file_sink
from di_effect_data.io.spec.redis import redis_source
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.ingestion._redis_snapshot.constants import DEFAULT_TRADE_DATE
from examples.data_platform.ingestion._redis_snapshot.constants import PIPELINE_NAME
from examples.data_platform.ingestion._redis_snapshot.constants import REDIS_MATCH
from examples.data_platform.ingestion._redis_snapshot.constants import REDIS_URI
from examples.data_platform.ingestion._redis_snapshot.constants import SNAPSHOT_FILENAME

# ============================================================================
# Public API
# ============================================================================


def build_redis_snapshot_spec(base_dir: Path) -> PipelineSpec:
    """Build the Redis snapshot pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    source = redis_source(
        REDIS_URI,
        match=REDIS_MATCH,
        decode=True,
    )
    sink = file_sink(path=str(base_dir / SNAPSHOT_FILENAME), fmt="json")

    extract = extract_step(name="extract_redis", source=source, outputs=("snapshot",))
    load = load_step(name="load_snapshot", inputs=("snapshot",), sink=sink)

    return (
        pipeline(
            PIPELINE_NAME,
            run_context=run_context,
            require_run_context=True,
        )
        .steps(extract, load)
        .build()
    )
