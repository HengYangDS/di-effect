"""Runner for the Redis snapshot example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.pipeline.plan.render import export_mermaid
from examples.data_platform.ingestion._redis_snapshot.constants import SNAPSHOT_FILENAME
from examples.data_platform.ingestion._redis_snapshot.io import _build_io_manager
from examples.data_platform.ingestion._redis_snapshot.io import _build_store
from examples.data_platform.ingestion._redis_snapshot.pipeline import build_redis_snapshot_spec

# ============================================================================
# Private Helpers
# ============================================================================


def _run_redis_snapshot_etl() -> dict[str, object]:
    """Run redis snapshot etl."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        store = _build_store()
        io_manager = _build_io_manager(store)
        spec = build_redis_snapshot_spec(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        snapshot = result.datasets["snapshot"]
        sink_path = base_dir / SNAPSHOT_FILENAME
        return {
            "name": spec.name,
            "edges": spec.edges,
            "mermaid": export_mermaid(spec),
            "snapshot_keys": sorted(snapshot.keys()),
            "rows_out": result.results.get("load_snapshot"),
            "sink_written": sink_path.exists(),
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_redis_snapshot_payload() -> dict[str, object]:
    """Build redis snapshot payload."""
    payload = _run_redis_snapshot_etl()
    payload["steps"] = (
        "extract_redis",
        "load_snapshot",
    )
    return payload
