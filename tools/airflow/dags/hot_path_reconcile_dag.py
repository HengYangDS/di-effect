"""Airflow DAG for hot path reconcile and PIT finalize (skeleton)."""

import json
import os
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Mapping


def _bootstrap_repo_paths() -> None:
    repo_root = Path(os.environ.get('DI_EFFECT_REPO', '/opt/airflow/di-effect'))
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    packages_dir = repo_root / 'packages'
    if not packages_dir.exists():
        return
    for entry in sorted(packages_dir.iterdir()):
        if not entry.is_dir():
            continue
        src = entry / 'src'
        if src.is_dir() and str(src) not in sys.path:
            sys.path.insert(0, str(src))


_bootstrap_repo_paths()

from di_effect_data.data_map import build_data_map_snapshot  # noqa: E402
from di_effect_data.pipeline import pipeline  # noqa: E402
from di_effect_data.pipeline import step  # noqa: E402
from di_effect_orchestration.airflow import AirflowAdapter  # noqa: E402


def _write_data_map_snapshot(path: Path, payload: Mapping[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')


def _apply_health_template(snapshot: Mapping[str, object], dataset_id: str) -> None:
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


@step(
    name='reconcile_minute_patch',
    inputs=('ds://market/minute_base', 'ds://market/minute_patch'),
    outputs=('ds://market/minute_rt',),
    metadata={
        'source.type': 'dolphindb',
        'source.database': 'dfs://market_hot',
        'source.table': 'minute_base',
        'sink.type': 'dolphindb',
        'sink.database': 'dfs://market_hot',
        'sink.table': 'minute_rt',
        'sink.mode': 'append',
        'resource.queue': 'cold_path',
    },
)
def reconcile_minute_patch() -> None:
    return None


@step(
    name='pit_finalize',
    inputs=('ds://market/minute_rt',),
    outputs=('ds://market/minute_pit',),
    metadata={
        'sink.type': 'dolphindb',
        'sink.database': 'dfs://market_hot',
        'sink.table': 'minute_pit',
        'sink.mode': 'append',
        'quality.profile': 'standard',
        'resource.queue': 'cold_path',
    },
)
def pit_finalize() -> None:
    return None


@step(
    name='data_map_snapshot',
    inputs=('ds://market/minute_pit',),
    outputs=('ds://catalog/data_map_snapshot',),
    metadata={
        'sink.type': 'file',
        'sink.path': 'var/tools/data_map/data_map.json',
        'sink.format': 'json',
        'resource.queue': 'cold_path',
    },
)
def data_map_snapshot() -> None:
    snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    snapshot = build_data_map_snapshot(_SPEC, snapshot_time=snapshot_time)
    _apply_health_template(snapshot, 'ds://market/minute_rt')
    _write_data_map_snapshot(Path('var/tools/data_map/data_map.json'), snapshot)
    return None


def build_hot_path_reconcile_pipeline():
    return (
        pipeline(
            'hot_path_reconcile',
            metadata={
                'catalog.name': 'market_hot_path_reconcile',
                'catalog.owner': 'data-platform',
                'catalog.tier': 'gold',
                'ownership.team': 'platform',
                'backfill.window': '1d',
                'lifecycle.retention_days': 365,
                'release.version': '2026.1',
            },
        )
        .schedule('0 3 * * *')
        .steps(reconcile_minute_patch, pit_finalize, data_map_snapshot)
        .connect(reconcile_minute_patch, pit_finalize)
        .connect(pit_finalize, data_map_snapshot)
        .build()
    )


def run_hot_path_reconcile_step(step_name: str) -> Dict[str, object]:
    return {'step': step_name, 'status': 'ok'}


_SPEC = build_hot_path_reconcile_pipeline()


def _task_factory(_spec, step, _payload):
    return {
        'python_callable': run_hot_path_reconcile_step,
        'op_kwargs': {'step_name': step.name},
    }


dag = AirflowAdapter(export_format='dag', task_factory=_task_factory).export(_SPEC)
