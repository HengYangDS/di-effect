"""Generate a data map snapshot for the demo service.

Optional:
- DI_EFFECT_DATA_MAP_HEALTH_PATH points to a JSON map of dataset health fields.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Mapping

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_pythonpath() -> None:
    """Internal helper for bootstrap pythonpath."""
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    packages_dir = REPO_ROOT / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


def _load_health_overrides() -> Mapping[str, Mapping[str, object]]:
    """Load health overrides."""
    raw = os.getenv('DI_EFFECT_DATA_MAP_HEALTH_PATH')
    if not raw:
        return {}
    path = Path(raw)
    if not path.is_absolute():
        path = REPO_ROOT / path
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(payload, Mapping):
        return {}
    return {
        str(dataset_id): fields
        for dataset_id, fields in payload.items()
        if isinstance(fields, Mapping)
    }


def _apply_health_overrides(
    snapshot: Mapping[str, object],
    overrides: Mapping[str, Mapping[str, object]],
) -> None:
    """Apply health overrides."""
    datasets = snapshot.get('datasets')
    if not isinstance(datasets, list):
        return
    for dataset in datasets:
        if not isinstance(dataset, dict):
            continue
        dataset_id = dataset.get('id')
        if not dataset_id:
            continue
        health = overrides.get(str(dataset_id))
        if health:
            dataset.update(health)


@step(outputs=('raw_bars',))
def extract_raw() -> int:
    return 1


@step(inputs=('raw_bars',), outputs=('factor_daily',))
def compute_factor(value: int) -> int:
    return value + 1


def main() -> int:
    spec = (
        pipeline(
            'a_share_data_map',
            metadata={
                'catalog.owner': 'quant-platform',
                'catalog.tier': 'gold',
                'governance.classification': 'internal',
                'release.version': 'v1',
            },
        )
        .steps(extract_raw, compute_factor)
        .build()
    )
    snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    snapshot = build_data_map_snapshot(spec, snapshot_time=snapshot_time)
    health_overrides = _load_health_overrides()
    if health_overrides:
        _apply_health_overrides(snapshot, health_overrides)
    base = os.getenv('DI_EFFECT_DATA_MAP_OUT_DIR')
    if base:
        out_dir = Path(base)
        if not out_dir.is_absolute():
            out_dir = REPO_ROOT / out_dir
    else:
        out_dir = REPO_ROOT / 'var' / 'tools' / 'data_map'
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / 'data_map.json'
    path.write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

# ============================================================================
# Module State
# ============================================================================

_BOOTSTRAP = _bootstrap_pythonpath()
