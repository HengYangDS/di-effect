"""Data map snapshot with hot path health extensions (PoC)."""

# ============================================================================
# Imports
# ============================================================================

import os
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Tuple

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from examples.solutions.data_platform._shared._health_snapshot_utils import apply_health_template
from examples.solutions.data_platform._shared._io_utils import write_json

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_E2E_ARTIFACTS_DIR = REPO_ROOT / 'var' / 'artifacts' / 'e2e'

# ============================================================================
# Helpers
# ============================================================================


def _env(name: str, default: str = '') -> str:
    """Read env."""
    value = os.getenv(name)
    if value:
        return value
    return default


def _resolve_artifacts_dir() -> Tuple[Path, bool]:
    """Resolve artifacts dir."""
    base = _env('DI_EFFECT_E2E_ARTIFACTS_DIR')
    if not base:
        base = str(DEFAULT_E2E_ARTIFACTS_DIR)
    path = Path(base) / 'data_map_hot_path_health'
    path.mkdir(parents=True, exist_ok=True)
    keep = _env('DI_EFFECT_E2E_KEEP_ARTIFACTS', 'true').strip().lower() in (
        '1',
        'true',
        'yes',
        'on',
    )
    return path, keep


@step(
    name='ingest_tick_events',
    outputs=('ds://ods/market/tick_ods',),
)
def _ingest_tick_events() -> None:
    return None


@step(
    name='minute_base_v0',
    inputs=('ds://ods/market/tick_ods',),
    outputs=('ds://market/minute_base',),
    metadata={
        'schema.name': 'minute_base_v1',
        'schema.version': '1.0',
    },
)
def _minute_base_v0() -> None:
    return None


@step(
    name='minute_patch',
    inputs=('ds://market/minute_base',),
    outputs=('ds://market/minute_patch',),
)
def _minute_patch() -> None:
    return None


@step(
    name='publish_minute_rt',
    inputs=('ds://market/minute_base', 'ds://market/minute_patch'),
    outputs=('ds://market/minute_rt',),
    metadata={
        'schema.name': 'minute_rt_v1',
        'schema.version': '1.0',
    },
)
def _publish_minute_rt() -> None:
    return None


def _build_hot_path_health_payload() -> Dict[str, object]:
    spec = (
        pipeline(
            'hot_path_health_snapshot',
            metadata={
                'catalog.owner': 'quant-platform',
                'catalog.tier': 'gold',
                'ownership.team': 'platform',
                'governance.classification': 'internal',
                'governance.region': 'cn-hk',
                'workload.class': 'hot',
                'release.version': '2026.1',
            },
        )
        .steps(_ingest_tick_events, _minute_base_v0, _minute_patch, _publish_minute_rt)
        .connect(_ingest_tick_events, _minute_base_v0)
        .connect(_minute_base_v0, _minute_patch)
        .connect(_minute_base_v0, _publish_minute_rt)
        .connect(_minute_patch, _publish_minute_rt)
        .build()
    )
    snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    snapshot = build_data_map_snapshot(spec, snapshot_time=snapshot_time)
    apply_health_template(snapshot, 'ds://market/minute_rt')
    return {
        'name': spec.name,
        'datasets': len(snapshot.get('datasets', [])),
        'data_map_snapshot': snapshot,
    }


def _run_hot_path_health_poc() -> Dict[str, object]:
    artifacts_dir, keep = _resolve_artifacts_dir()
    payload = _build_hot_path_health_payload()
    write_json(artifacts_dir / 'data_map_snapshot.json', payload['data_map_snapshot'])
    payload['artifacts_dir'] = str(artifacts_dir)
    if not keep:
        for path in artifacts_dir.iterdir():
            if path.is_file():
                path.unlink()
        artifacts_dir.rmdir()
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    result = _run_hot_path_health_poc()
    print('name:', result['name'])
    print('datasets:', result['datasets'])
    print('artifacts_dir:', result['artifacts_dir'])


if __name__ == '__main__':
    main()
