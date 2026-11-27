"""Pipeline builder for the object store example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.spec.object_store import ftp_sink
from di_effect_data.io.spec.object_store import oss_sink
from di_effect_data.io.spec.object_store import s3_source
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.ingestion._object_store.constants import DEFAULT_TRADE_DATE
from examples.data_platform.ingestion._object_store.constants import FTP_URI
from examples.data_platform.ingestion._object_store.constants import OSS_URI
from examples.data_platform.ingestion._object_store.constants import PIPELINE_NAME
from examples.data_platform.ingestion._object_store.constants import S3_BUCKET
from examples.data_platform.ingestion._object_store.constants import S3_KEY
from examples.data_platform.ingestion._object_store.steps import parse_bars

# ============================================================================
# Public API
# ============================================================================


def build_object_store_spec() -> object:
    """Build the object-store ingestion pipeline spec."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    source = s3_source(uri=f"s3://{S3_BUCKET}/{S3_KEY}", fmt="csv")
    sink_oss = oss_sink(uri=OSS_URI, fmt="json")
    sink_ftp = ftp_sink(uri=FTP_URI, fmt="json")

    extract = extract_step(name="extract_bars", source=source, outputs=("bars_raw",))
    load_oss = load_step(name="load_oss", inputs=("bars_rows",), sink=sink_oss)
    load_ftp = load_step(name="load_ftp", inputs=("bars_rows",), sink=sink_ftp)

    return (
        pipeline(
            PIPELINE_NAME,
            run_context=run_context,
            require_run_context=True,
        )
        .steps(extract, parse_bars, load_oss, load_ftp)
        .build()
    )
