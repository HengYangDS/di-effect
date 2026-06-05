"""Pipeline builder for the multi-source fusion example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.file import file_sink
from di_effect_data.io.spec.file import file_source
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.fusion._multi_source_fusion.constants import DEFAULT_TRADE_DATE
from examples.data_platform.fusion._multi_source_fusion.constants import FUSED_CSV_FILENAME
from examples.data_platform.fusion._multi_source_fusion.constants import FUSED_DDB_FILENAME
from examples.data_platform.fusion._multi_source_fusion.constants import PIPELINE_NAME
from examples.data_platform.fusion._multi_source_fusion.constants import SINK_DATABASE
from examples.data_platform.fusion._multi_source_fusion.constants import SINK_TABLE
from examples.data_platform.fusion._multi_source_fusion.constants import SQL_RESOURCE_URI
from examples.data_platform.fusion._multi_source_fusion.steps import merge_bars

# ============================================================================
# Public API
# ============================================================================


def build_multi_source_fusion_spec(base_dir: Path, db_path: Path, csv_path: Path) -> PipelineSpec:
    """Build the multi-source fusion pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    extract_rdbms = extract_step(
        name='extract_rdbms',
        source=rdbms_source(table='daily_bars', database=str(db_path)),
        outputs=('bars_rdbms',),
        metadata={RESOURCE_URI: SQL_RESOURCE_URI, SQL_DIALECT: 'mysql'},
    )
    extract_csv = extract_step(
        name='extract_csv',
        source=file_source(path=str(csv_path), fmt='csv', params={'infer_types': True}),
        outputs=('bars_csv',),
    )
    load_ddb = load_step(
        name='load_ddb',
        inputs=('bars_fused',),
        sink=dolphindb_sink(
            database=SINK_DATABASE,
            table=SINK_TABLE,
            path=str(base_dir / FUSED_DDB_FILENAME),
        ),
    )
    load_csv = load_step(
        name='load_csv',
        inputs=('bars_fused',),
        sink=file_sink(path=str(base_dir / FUSED_CSV_FILENAME), fmt='csv'),
    )

    builder = pipeline(
        PIPELINE_NAME,
        run_context=run_context,
        require_run_context=True,
        metadata={'pipeline.ir.hash': 'dummy-hash-multi-fusion'},
    ).steps(extract_rdbms, extract_csv, merge_bars, load_ddb, load_csv)
    return builder.build()
