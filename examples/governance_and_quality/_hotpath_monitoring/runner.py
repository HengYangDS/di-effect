"""Payload builders for the hot path health example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from examples.governance_and_quality._hotpath_monitoring.constants import DS_MINUTE_RT
from examples.governance_and_quality._hotpath_monitoring.constants import SNAPSHOT_TIME
from examples.governance_and_quality._hotpath_monitoring.pipeline import build_hot_path_health_spec
from examples.solutions.data_platform._shared._artifact_io import write_json
from examples.solutions.data_platform._shared._data_map_health import apply_health_template
from examples.solutions.data_platform._shared._runtime_environment import cleanup_artifacts_dir
from examples.solutions.data_platform._shared._runtime_environment import resolve_e2e_artifacts_dir

# ============================================================================
# Private Helpers
# ============================================================================


def _build_hot_path_health_payload() -> Dict[str, object]:
    """Build hot path health payload."""
    spec = build_hot_path_health_spec()
    snapshot = build_data_map_snapshot((spec,), snapshot_time=SNAPSHOT_TIME)
    apply_health_template(snapshot, DS_MINUTE_RT)
    datasets = snapshot.get('datasets', [])
    return {
        'name': spec.name,
        'datasets': len(datasets) if isinstance(datasets, list) else 0,
        'data_map_snapshot': snapshot,
    }


def _run_hot_path_health_poc() -> Dict[str, object]:
    """Run hot path health poc."""
    artifacts_dir, keep = resolve_e2e_artifacts_dir('data_map_hot_path_health', keep_default=True)
    payload = _build_hot_path_health_payload()
    write_json(artifacts_dir / 'data_map_snapshot.json', payload['data_map_snapshot'])
    payload['artifacts_dir'] = str(artifacts_dir)
    if not keep:
        cleanup_artifacts_dir(artifacts_dir)
    return payload
