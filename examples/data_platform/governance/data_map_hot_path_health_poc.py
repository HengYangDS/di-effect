"""Data map snapshot with hot path health extensions (PoC)."""

import os
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Tuple

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step
from examples.data_platform._shared._io_utils import write_json

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_E2E_ARTIFACTS_DIR = REPO_ROOT / 'var' / 'artifacts' / 'e2e'


def _env(name: str, default: str = '') -> str:
    value = os.getenv(name)
    if value:
        return value
    return default


def _resolve_artifacts_dir() -> Tuple[Path, bool]:
    base = _env('DI_EFFECT_E2E_ARTIFACTS_DIR')
    if not base:
        base = str(DEFAULT_E2E_ARTIFACTS_DIR)
    path = Path(base) / 'data_map_hot_path_health'
    path.mkdir(parents=True, exist_ok=True)
    keep = _env('DI_EFFECT_E2E_KEEP_ARTIFACTS', 'true').strip().lower() in ('1', 'true', 'yes', 'on')
    return path, keep


@step(
    name='ingest_tick_events',
    outputs=('ds://ods/market/tick_ods',),
)
def ingest_tick_events() -> None:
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
def minute_base_v0() -> None:
    return None


@step(
    name='minute_patch',
    inputs=('ds://market/minute_base',),
    outputs=('ds://market/minute_patch',),
)
def minute_patch() -> None:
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
def publish_minute_rt() -> None:
    return None


def _apply_health_extension(snapshot: Mapping[str, object], dataset_id: str) -> None:
    datasets = snapshot.get('datasets')
    if not isinstance(datasets, list):
        return
    for dataset in datasets:
        if not isinstance(dataset, dict):
            continue
        if dataset.get('id') != dataset_id:
            continue
        dataset.update(
            {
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
        )
        return


def build_hot_path_health_payload() -> Dict[str, object]:
    spec = (
        pipeline(
            'hot_path_health_snapshot',
            metadata={
                'catalog.owner': 'quant-platform',
                'catalog.tier': 'gold',
                'ownership.team': 'platform',
                'governance.classification': 'internal',
                'release.version': '2026.1',
            },
        )
        .steps(ingest_tick_events, minute_base_v0, minute_patch, publish_minute_rt)
        .connect(ingest_tick_events, minute_base_v0)
        .connect(minute_base_v0, minute_patch)
        .connect(minute_base_v0, publish_minute_rt)
        .connect(minute_patch, publish_minute_rt)
        .build()
    )
    snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    snapshot = build_data_map_snapshot(spec, snapshot_time=snapshot_time)
    _apply_health_extension(snapshot, 'ds://market/minute_rt')
    return {
        'name': spec.name,
        'datasets': len(snapshot.get('datasets', [])),
        'data_map_snapshot': snapshot,
    }


def run_hot_path_health_poc() -> Dict[str, object]:
    artifacts_dir, keep = _resolve_artifacts_dir()
    payload = build_hot_path_health_payload()
    write_json(artifacts_dir / 'data_map_snapshot.json', payload['data_map_snapshot'])
    payload['artifacts_dir'] = str(artifacts_dir)
    if not keep:
        for path in artifacts_dir.iterdir():
            if path.is_file():
                path.unlink()
        artifacts_dir.rmdir()
    return payload


if __name__ == '__main__':
    result = run_hot_path_health_poc()
    print('name:', result['name'])
    print('datasets:', result['datasets'])
    print('artifacts_dir:', result['artifacts_dir'])
