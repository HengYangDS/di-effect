"""Runner for the multi-source fusion example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.pipeline.plan.render import export_mermaid
from examples.data_platform._runtime._artifact_io import write_csv
from examples.data_platform.fusion._multi_source_fusion.constants import CSV_FILENAME
from examples.data_platform.fusion._multi_source_fusion.constants import DB_FILENAME
from examples.data_platform.fusion._multi_source_fusion.constants import FUSED_CSV_FILENAME
from examples.data_platform.fusion._multi_source_fusion.constants import FUSED_DDB_FILENAME
from examples.data_platform.fusion._multi_source_fusion.io import _build_io_manager
from examples.data_platform.fusion._multi_source_fusion.pipeline import (
    build_multi_source_fusion_spec,
)
from examples.data_platform.fusion._multi_source_fusion.sources import _bootstrap_sqlite
from examples.data_platform.fusion._multi_source_fusion.sources import _build_source_rows

# ============================================================================
# Private Helpers
# ============================================================================


def _run_multi_source_etl() -> dict[str, object]:
    """Run multi source etl."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / DB_FILENAME
        csv_path = base_dir / CSV_FILENAME
        rdbms_rows, csv_rows, faker_used = _build_source_rows()
        _bootstrap_sqlite(str(db_path), rdbms_rows)
        write_csv(csv_path, csv_rows)

        spec = build_multi_source_fusion_spec(base_dir, db_path, csv_path)
        io_manager = _build_io_manager()
        result = run_pipeline_with_io(spec, io_manager)

        ddb_path = base_dir / FUSED_DDB_FILENAME
        out_csv = base_dir / FUSED_CSV_FILENAME
        return {
            "name": spec.name,
            "edges": spec.edges,
            "mermaid": export_mermaid(spec),
            "rows_in": {
                "rdbms": len(result.datasets["bars_rdbms"]),
                "csv": len(result.datasets["bars_csv"]),
            },
            "rows_fused": len(result.datasets["bars_fused"]),
            "rows_out": {
                "load_ddb": result.results.get("load_ddb"),
                "load_csv": result.results.get("load_csv"),
            },
            "sinks_written": {
                "dolphindb": ddb_path.exists(),
                "csv": out_csv.exists(),
            },
            "faker_used": faker_used,
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_multi_source_payload() -> dict[str, object]:
    """Build multi source payload."""
    payload = _run_multi_source_etl()
    payload["steps"] = (
        "extract_rdbms",
        "extract_csv",
        "_merge_bars",
        "load_ddb",
        "load_csv",
    )
    return payload
