"""Runner for the RDBMS connector example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.pipeline.plan.render import export_mermaid
from examples.data_platform.ingestion._rdbms_connector.constants import DB_FILENAME
from examples.data_platform.ingestion._rdbms_connector.constants import SINK_CSV_FILENAME
from examples.data_platform.ingestion._rdbms_connector.constants import SINK_DDB_FILENAME
from examples.data_platform.ingestion._rdbms_connector.io import _build_io_manager
from examples.data_platform.ingestion._rdbms_connector.pipeline import build_rdbms_spec
from examples.data_platform.ingestion._rdbms_connector.sqlite import _bootstrap_sqlite

# ============================================================================
# Private Helpers
# ============================================================================


def _run_rdbms_etl() -> dict[str, object]:
    """Run rdbms etl."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / DB_FILENAME
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = build_rdbms_spec(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        ddb_path = base_dir / SINK_DDB_FILENAME
        csv_path = base_dir / SINK_CSV_FILENAME
        return {
            "name": spec.name,
            "edges": spec.edges,
            "mermaid": export_mermaid(spec),
            "rows_in": len(result.datasets["bars_raw"]),
            "rows_out": {
                "load_ddb": result.results.get("load_ddb"),
                "load_csv": result.results.get("load_csv"),
            },
            "sinks_written": {
                "dolphindb": ddb_path.exists(),
                "csv": csv_path.exists(),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_rdbms_payload() -> dict[str, object]:
    """Build rdbms payload."""
    payload = _run_rdbms_etl()
    payload["steps"] = (
        "extract_rdbms",
        "transform_bars",
        "load_ddb",
        "load_csv",
    )
    return payload
