"""Generate a data map snapshot for the demo service.

Optional:
- DI_EFFECT_DATA_MAP_HEALTH_PATH points to a JSON map of dataset health fields.
"""

# ============================================================================
# Imports
# ============================================================================

import json  # noqa: I001 - keep section spacing aligned with module layout rules
import os
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Mapping
from typing import Optional

try:
    from di_effect_stdlib.config.env import get_env as _get_env
except ImportError:  # pragma: no cover - optional package
    _get_env = None

# ============================================================================
# Local Imports
# ============================================================================

from scripts._shared._bootstrap import bootstrap_repo_paths

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]

# ============================================================================
# Helpers
# ============================================================================


def _read_env(name: str) -> Optional[str]:
    """Read environment value with optional stdlib support."""
    if _get_env is None:
        return os.getenv(name)
    return _get_env(name, default=None)


def _load_health_overrides() -> Mapping[str, Mapping[str, object]]:
    """Load health overrides."""
    raw = _read_env('DI_EFFECT_DATA_MAP_HEALTH_PATH')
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


def _build_spec():
    from di_effect_data.pipeline.steps import pipeline
    from di_effect_data.pipeline.steps import step

    @step(outputs=('raw_bars',))
    def _extract_raw() -> int:
        return 1

    @step(inputs=('raw_bars',), outputs=('factor_daily',))
    def _compute_factor(value: int) -> int:
        return value + 1

    return (
        pipeline(
            'a_share_data_map',
            metadata={
                'catalog.owner': 'quant-platform',
                'catalog.tier': 'gold',
                'governance.classification': 'internal',
                'release.version': 'v1',
            },
        )
        .steps(_extract_raw, _compute_factor)
        .build()
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    bootstrap_repo_paths(Path(__file__))
    from di_effect_data.data_map import build_data_map_snapshot

    spec = _build_spec()
    snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    snapshot = build_data_map_snapshot(spec, snapshot_time=snapshot_time)
    health_overrides = _load_health_overrides()
    if health_overrides:
        _apply_health_overrides(snapshot, health_overrides)
    base = _read_env('DI_EFFECT_DATA_MAP_OUT_DIR')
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


if __name__ == '__main__':
    raise SystemExit(main())
