"""Airflow DAG for hot path reconcile and PIT finalize (skeleton)."""

import os
import sys
from pathlib import Path
from typing import Dict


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

from di_effect_data.pipeline import pipeline  # noqa: E402
from di_effect_data.pipeline import step  # noqa: E402
from di_effect_orchestration.airflow import AirflowAdapter  # noqa: E402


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
        .steps(reconcile_minute_patch, pit_finalize)
        .connect(reconcile_minute_patch, pit_finalize)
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
