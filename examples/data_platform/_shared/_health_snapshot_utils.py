"""Shared helpers for data map health snapshots."""

# ============================================================================
# Imports
# ============================================================================

import copy
import json
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

DEFAULT_HOT_PATH_HEALTH: Dict[str, object] = {
    'health_score': 92,
    'health_status': 'green',
    'health_components': {
        'latency': 0.96,
        'freshness': 0.94,
        'quality': 1.0,
        'backlog': 0.88,
        'coverage': 0.98,
    },
    'hot_e2e_latency_p99_ms': 3800,
    'minute_publish_delay_p99_ms': 4200,
    'patch_backlog_rows': 12000,
    'backlog_limit_rows': 100000,
    'freshness_sla_s': 5,
    'last_degradation_step': 'watermark_increase',
    'last_backfill_window': '2026-02-10T03:00:00Z/2026-02-10T03:10:00Z',
}


__all__ = [
    'DEFAULT_HOT_PATH_HEALTH',
    'apply_health_template',
    'write_data_map_snapshot',
]

# ============================================================================
# Helpers
# ============================================================================


def apply_health_template(
    snapshot: Mapping[str, object],
    dataset_id: str,
    *,
    template: Optional[Mapping[str, object]] = None,
) -> bool:
    datasets = snapshot.get('datasets')
    if not isinstance(datasets, list):
        return False
    health = copy.deepcopy(template or DEFAULT_HOT_PATH_HEALTH)
    for dataset in datasets:
        if not isinstance(dataset, dict):
            continue
        if dataset.get('id') != dataset_id:
            continue
        dataset.update(health)
        return True
    return False


def write_data_map_snapshot(path: Path, payload: Mapping[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
