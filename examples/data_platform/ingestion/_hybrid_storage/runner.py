"""Runner for the hybrid storage example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.pipeline.plan.render import export_mermaid
from examples.data_platform.ingestion._hybrid_storage.constants import CURATED_KEY
from examples.data_platform.ingestion._hybrid_storage.constants import DB_FILENAME
from examples.data_platform.ingestion._hybrid_storage.constants import RAW_KEY
from examples.data_platform.ingestion._hybrid_storage.constants import S3_BUCKET
from examples.data_platform.ingestion._hybrid_storage.pipeline import build_db_to_object_store_spec
from examples.data_platform.ingestion._hybrid_storage.pipeline import build_object_store_to_db_spec
from examples.data_platform.ingestion._hybrid_storage.s3 import _build_io_manager

# ============================================================================
# Private Helpers
# ============================================================================


def _run_db_object_store_etl() -> dict[str, object]:
    """Run db object store etl."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        s3_store = {
            (
                S3_BUCKET,
                RAW_KEY,
            ): (
                b"symbol,report_end,net_income\n"
                b"600000.SH,2023-12-31,230000.0\n"
                b"000001.SZ,2023-12-31,150000.0\n"
            ),
        }
        io_manager = _build_io_manager(s3_store)

        load_spec = build_object_store_to_db_spec(base_dir)
        load_result = run_pipeline_with_io(load_spec, io_manager)

        export_spec = build_db_to_object_store_spec(base_dir)
        export_result = run_pipeline_with_io(export_spec, io_manager)

        return {
            "object_to_db": {
                "name": load_spec.name,
                "rows_in": len(load_result.datasets["fundamentals_rows"]),
                "rows_out": load_result.results.get("load_db"),
                "db_written": (base_dir / DB_FILENAME).exists(),
                "mermaid": export_mermaid(load_spec),
            },
            "db_to_object": {
                "name": export_spec.name,
                "rows_in": len(export_result.datasets["fundamentals_curated"]),
                "rows_out": export_result.results.get("load_object"),
                "object_written": (S3_BUCKET, CURATED_KEY) in s3_store,
                "mermaid": export_mermaid(export_spec),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_db_object_store_payload() -> dict[str, object]:
    """Build db object store payload."""
    payload = _run_db_object_store_etl()
    payload["object_to_db"]["steps"] = (
        "extract_fundamentals",
        "parse_fundamentals",
        "transform_fundamentals",
        "load_db",
    )
    payload["db_to_object"]["steps"] = (
        "extract_db",
        "prepare_export",
        "load_object",
    )
    return payload
