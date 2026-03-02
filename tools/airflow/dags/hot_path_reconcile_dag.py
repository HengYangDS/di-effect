"""Airflow DAG for hot path reconcile and PIT finalize (skeleton)."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from functools import lru_cache
from pathlib import Path
from typing import Dict

# ============================================================================
# Local Imports
# ============================================================================

try:
    from di_effect_compat.cache import cache
except ImportError:
    cache = lru_cache(maxsize=None)

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step
from di_effect_orchestration.airflow import AirflowAdapter
from di_effect_tooling.repo.bootstrap import bootstrap_repo_paths
from examples.solutions.data_platform._shared._health_snapshot_utils import apply_health_template
from examples.solutions.data_platform._shared._health_snapshot_utils import write_data_map_snapshot

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = bootstrap_repo_paths(Path(__file__))
DATA_MAP_PATH = REPO_ROOT / 'var' / 'tools' / 'data_map' / 'data_map.json'

# ============================================================================
# Helpers
# ============================================================================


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
    """Reconcile minute patch."""
    return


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
    """Pit finalize."""
    return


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
    """Data map snapshot."""
    snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    spec = _build_hot_path_reconcile_pipeline()
    snapshot = build_data_map_snapshot(spec, snapshot_time=snapshot_time)
    apply_health_template(snapshot, 'ds://market/minute_rt')
    write_data_map_snapshot(DATA_MAP_PATH, snapshot)


@cache
def _build_hot_path_reconcile_pipeline():
    """Build hot path reconcile pipeline."""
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
    """Run hot path reconcile step."""
    return {'step': step_name, 'status': 'ok'}


def _task_factory(_spec, step, _payload):
    """Return task factory."""
    return {
        'python_callable': _run_hot_path_reconcile_step,
        'op_kwargs': {'step_name': step.name},
    }


def _build_dag():
    """Build DAG definition."""
    spec = _build_hot_path_reconcile_pipeline()
    return AirflowAdapter(export_format='dag', task_factory=_task_factory).export(spec)


# ============================================================================
# Definitions
# ============================================================================

dag = _build_dag()
