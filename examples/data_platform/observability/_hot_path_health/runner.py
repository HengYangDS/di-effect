"""Payload builders for the hot path health example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from examples.data_platform._runtime._artifact_io import write_json
from examples.data_platform._runtime._data_map_health import apply_health_template
from examples.data_platform._runtime._runtime_environment import cleanup_artifacts_dir
from examples.data_platform._runtime._runtime_environment import resolve_e2e_artifacts_dir
from examples.data_platform.observability._hot_path_health.constants import DS_MINUTE_RT
from examples.data_platform.observability._hot_path_health.constants import SNAPSHOT_TIME
from examples.data_platform.observability._hot_path_health.pipeline import (
    build_hot_path_health_spec,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _build_hot_path_health_payload() -> dict[str, object]:
    """Build hot path health payload."""
    spec = build_hot_path_health_spec()
    snapshot = build_data_map_snapshot((spec,), snapshot_time=SNAPSHOT_TIME)
    apply_health_template(snapshot, DS_MINUTE_RT)
    datasets = snapshot.get("datasets", [])
    return {
        "name": spec.name,
        "datasets": len(datasets) if isinstance(datasets, list) else 0,
        "data_map_snapshot": snapshot,
    }


def _run_hot_path_health_reference() -> dict[str, object]:
    """Run the hot-path health reference."""
    artifacts_dir, keep = resolve_e2e_artifacts_dir("data_map_hot_path_health", keep_default=True)
    payload = _build_hot_path_health_payload()
    write_json(artifacts_dir / "data_map_snapshot.json", payload["data_map_snapshot"])
    payload["artifacts_dir"] = str(artifacts_dir)
    if not keep:
        cleanup_artifacts_dir(artifacts_dir)
    return payload
