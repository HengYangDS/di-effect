"""Pipeline builder for the RDBMS connector example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.file import file_sink
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.ingestion._rdbms_connector.constants import DB_FILENAME
from examples.data_platform.ingestion._rdbms_connector.constants import DEFAULT_TRADE_DATE
from examples.data_platform.ingestion._rdbms_connector.constants import PIPELINE_NAME
from examples.data_platform.ingestion._rdbms_connector.constants import SINK_CSV_FILENAME
from examples.data_platform.ingestion._rdbms_connector.constants import SINK_DATABASE
from examples.data_platform.ingestion._rdbms_connector.constants import SINK_DDB_FILENAME
from examples.data_platform.ingestion._rdbms_connector.constants import SINK_TABLE
from examples.data_platform.ingestion._rdbms_connector.constants import SQL_RESOURCE_URI
from examples.data_platform.ingestion._rdbms_connector.steps import transform_bars

# ============================================================================
# Public API
# ============================================================================


def build_rdbms_spec(base_dir: Path) -> PipelineSpec:
    """Build the RDBMS connector pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    source = rdbms_source(
        table="daily_prices",
        database=str(base_dir / DB_FILENAME),
    )
    sink_ddb = dolphindb_sink(
        database=SINK_DATABASE,
        table=SINK_TABLE,
        path=str(base_dir / SINK_DDB_FILENAME),
    )
    sink_csv = file_sink(path=str(base_dir / SINK_CSV_FILENAME), fmt="csv")

    extract = extract_step(
        name="extract_rdbms",
        source=source,
        outputs=("bars_raw",),
        metadata={RESOURCE_URI: SQL_RESOURCE_URI, SQL_DIALECT: "mysql"},
    )
    load_ddb = load_step(
        name="load_ddb",
        inputs=("bars_curated",),
        sink=sink_ddb,
    )
    load_csv = load_step(
        name="load_csv",
        inputs=("bars_curated",),
        sink=sink_csv,
    )

    builder = pipeline(
        PIPELINE_NAME,
        run_context=run_context,
        require_run_context=True,
        metadata={"pipeline.ir.hash": "dummy-hash-rdbms"},
    ).steps(extract, transform_bars, load_ddb, load_csv)
    return builder.build()
