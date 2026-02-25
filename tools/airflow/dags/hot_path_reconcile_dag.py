"""Airflow DAG for hot path reconcile and PIT finalize (skeleton)."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from datetime import datetime
from datetime import timezone
from functools import lru_cache
from pathlib import Path
from typing import Dict

try:
    from di_effect_compat.cache import cache
except ImportError:
    cache = lru_cache(maxsize=None)

# ============================================================================
# Local Imports
# ============================================================================

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step
from di_effect_orchestration.airflow import AirflowAdapter
from examples.solutions.data_platform._shared._health_snapshot_utils import apply_health_template
from examples.solutions.data_platform._shared._health_snapshot_utils import write_data_map_snapshot

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_repo_paths() -> None:
    """Bootstrap repo paths."""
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


@step(
    name='reconcile_minute_patch',
    inputs=('ds://market/minute_base', 'ds://market/minute_patch'),
    outputs=('ds://market/minute_rt',),
    metadata={
        'source.type': 'dolphindb',
        'source.table': 'minute_base',
        DDB_DATABASE: 'dfs://market_hot',
        RESOURCE_URI: 'res://di-effect/examples/ddb/examples/market/reconcile_minute_patch@v1',
        RESOURCE_TYPE: 'ddb',
        DDB_TARGET_TABLE: 'minute_rt',
        'sink.type': 'dolphindb',
        'sink.database': 'dfs://market_hot',
        'sink.table': 'minute_rt',
        'sink.mode': 'append',
        'resource.queue': 'cold_path',
    },
)
def _reconcile_minute_patch() -> None:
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
        'resource.queue': 'cold_path',
    },
)
def _pit_finalize() -> None:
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
def _data_map_snapshot() -> None:
    snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    spec = _build_hot_path_reconcile_pipeline()
    snapshot = build_data_map_snapshot(spec, snapshot_time=snapshot_time)
    apply_health_template(snapshot, 'ds://market/minute_rt')
    write_data_map_snapshot(Path('var/tools/data_map/data_map.json'), snapshot)


@cache
def _build_hot_path_reconcile_pipeline():
    return (
        pipeline(
            'hot_path_reconcile',
            metadata={
                'catalog.name': 'market_hot_path_reconcile',
                'catalog.owner': 'data-platform',
                'catalog.tier': 'gold',
                'dataset.id': 'ds://market/minute_pit',
                'ownership.team': 'platform',
                'backfill.window': '1d',
                'lifecycle.retention_days': 365,
                'quality.profile': 'standard',
                'release.version': '2026.1',
            },
        )
        .schedule('0 3 * * *')
        .steps(_reconcile_minute_patch, _pit_finalize, _data_map_snapshot)
        .build()
    )


def _run_hot_path_reconcile_step(step_name: str) -> Dict[str, object]:
    return {'step': step_name, 'status': 'ok'}


def _task_factory(_spec, step, _payload):
    """Return task factory."""
    return {
        'python_callable': _run_hot_path_reconcile_step,
        'op_kwargs': {'step_name': step.name},
    }


def _build_dag():
    """Build DAG definition."""
    _bootstrap_repo_paths()
    spec = _build_hot_path_reconcile_pipeline()
    return AirflowAdapter(export_format='dag', task_factory=_task_factory).export(spec)


# ============================================================================
# Definitions
# ============================================================================

dag = _build_dag()
