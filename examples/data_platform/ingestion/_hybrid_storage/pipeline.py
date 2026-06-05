"""Pipeline builders for the hybrid storage example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.io.spec.database.rdbms.sink import rdbms_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.object_store import s3_sink
from di_effect_data.io.spec.object_store import s3_source
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.ingestion._hybrid_storage.constants import CURATED_KEY
from examples.data_platform.ingestion._hybrid_storage.constants import DB_FILENAME
from examples.data_platform.ingestion._hybrid_storage.constants import DEFAULT_TRADE_DATE
from examples.data_platform.ingestion._hybrid_storage.constants import PIPELINE_DB_TO_OBJECT
from examples.data_platform.ingestion._hybrid_storage.constants import PIPELINE_OBJECT_TO_DB
from examples.data_platform.ingestion._hybrid_storage.constants import RAW_KEY
from examples.data_platform.ingestion._hybrid_storage.constants import S3_BUCKET
from examples.data_platform.ingestion._hybrid_storage.steps import parse_fundamentals
from examples.data_platform.ingestion._hybrid_storage.steps import prepare_export
from examples.data_platform.ingestion._hybrid_storage.steps import transform_fundamentals

# ============================================================================
# Public API
# ============================================================================


def build_object_store_to_db_spec(base_dir: Path) -> PipelineSpec:
    """Build the object-store-to-DB pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    source = s3_source(uri=f's3://{S3_BUCKET}/{RAW_KEY}', fmt='csv')
    sink = rdbms_sink(
        table='a_share_fundamentals',
        database=str(base_dir / DB_FILENAME),
        mode='overwrite',
    )

    extract = extract_step(
        name='extract_fundamentals',
        source=source,
        outputs=('fundamentals_raw',),
    )
    load_db = load_step(name='load_db', inputs=('fundamentals_curated',), sink=sink)

    return (
        pipeline(
            PIPELINE_OBJECT_TO_DB,
            run_context=run_context,
            require_run_context=True,
            metadata={'pipeline.ir.hash': 'dummy-hash-obj-to-db'},
        )
        .steps(extract, parse_fundamentals, transform_fundamentals, load_db)
        .build()
    )


def build_db_to_object_store_spec(base_dir: Path) -> PipelineSpec:
    """Build the DB-to-object-store pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    source = rdbms_source(
        table='a_share_fundamentals',
        database=str(base_dir / DB_FILENAME),
    )
    sink = s3_sink(uri=f's3://{S3_BUCKET}/{CURATED_KEY}', fmt='json')

    extract = extract_step(name='extract_db', source=source, outputs=('fundamentals_curated',))
    load_object = load_step(name='load_object', inputs=('fundamentals_export',), sink=sink)

    return (
        pipeline(
            PIPELINE_DB_TO_OBJECT,
            run_context=run_context,
            require_run_context=True,
            metadata={'pipeline.ir.hash': 'dummy-hash-db-to-obj'},
        )
        .steps(extract, prepare_export, load_object)
        .build()
    )
