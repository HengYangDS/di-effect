"""Runner for the CDC-to-PIT example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.pipeline.plan.render import export_mermaid
from examples.data_platform.cdc_pit._cdc_to_pit.constants import CHECKPOINT_FILENAME
from examples.data_platform.cdc_pit._cdc_to_pit.constants import DB_FILENAME
from examples.data_platform.cdc_pit._cdc_to_pit.constants import ZIPPER_FILENAME
from examples.data_platform.cdc_pit._cdc_to_pit.io import _build_io_manager
from examples.data_platform.cdc_pit._cdc_to_pit.pipeline import build_cdc_pit_spec
from examples.data_platform.cdc_pit._cdc_to_pit.sqlite import _bootstrap_sqlite

# ============================================================================
# Private Helpers
# ============================================================================


def _run_cdc_pit_etl() -> dict[str, object]:
    """Run cdc pit etl."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / DB_FILENAME
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = build_cdc_pit_spec(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        zipper_path = base_dir / ZIPPER_FILENAME
        checkpoint_path = base_dir / CHECKPOINT_FILENAME
        zipper_rows = result.datasets.get("bars_zipper") or []
        return {
            "name": spec.name,
            "edges": spec.edges,
            "mermaid": export_mermaid(spec),
            "rows_in": len(result.datasets.get("bars_cdc") or []),
            "zipper_rows": len(zipper_rows),
            "rows_out": {
                "load_zipper": result.results.get("load_zipper"),
                "load_checkpoint": result.results.get("load_checkpoint"),
            },
            "sinks_written": {
                "dolphindb": zipper_path.exists(),
                "checkpoint": checkpoint_path.exists(),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_cdc_pit_payload() -> dict[str, object]:
    """Build cdc pit payload."""
    payload = _run_cdc_pit_etl()
    payload["steps"] = (
        "extract_cdc",
        "_merge_zipper",
        "_select_zipper",
        "_select_checkpoint",
        "load_zipper",
        "load_checkpoint",
    )
    return payload
