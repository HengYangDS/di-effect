"""Tests for canonical hot-path pipeline specs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from examples.data_platform.hot_path.pipeline import DATA_MAP_SNAPSHOT_TIME
from examples.data_platform.hot_path.pipeline import build_hot_path_l1_skeleton_spec
from examples.data_platform.hot_path.pipeline import build_hot_path_reconcile_spec
from examples.data_platform.observability._hot_path_health.constants import (
    SNAPSHOT_TIME as HOT_PATH_HEALTH_SNAPSHOT_TIME,
)
from examples.data_platform.observability._hot_path_health.runner import (
    _build_hot_path_health_payload,
)
from tests._json import parse_json_mapping_text

if TYPE_CHECKING:
    from collections.abc import Callable

# ============================================================================
# Tests
# ============================================================================


def test_build_hot_path_l1_skeleton_spec_is_canonical(tmp_path: Path) -> None:
    spec = build_hot_path_l1_skeleton_spec(data_map_path=tmp_path / 'data_map.json')

    assert spec.name == 'hot_path_l1_skeleton'
    assert spec.metadata['trigger.type'] == 'event'
    assert spec.metadata['trigger.source'] == 'kafka'
    assert spec.metadata['dataset.id'] == 'ds://market/minute_rt'
    assert spec.step_names() == (
        'ingest_tick_events',
        'minute_base_v0',
        'minute_patch',
        'hot_sla_monitor',
        'hot_health_score',
        'data_map_snapshot',
    )
    assert set(spec.deterministic_edges()) == {
        ('ingest_tick_events', 'minute_base_v0'),
        ('minute_base_v0', 'minute_patch'),
        ('minute_base_v0', 'hot_sla_monitor'),
        ('hot_sla_monitor', 'hot_health_score'),
        ('hot_health_score', 'data_map_snapshot'),
    }


def test_build_hot_path_reconcile_spec_is_canonical(tmp_path: Path) -> None:
    spec = build_hot_path_reconcile_spec(data_map_path=tmp_path / 'data_map.json')

    assert spec.name == 'hot_path_reconcile'
    assert spec.schedule == '0 3 * * *'
    assert spec.metadata['dataset.id'] == 'ds://market/minute_pit'
    assert spec.metadata['backfill.window'] == '1d'
    assert spec.step_names() == (
        'reconcile_minute_patch',
        'pit_finalize',
        'data_map_snapshot',
    )


def test_hot_path_data_map_step_uses_stable_snapshot_time(tmp_path: Path) -> None:
    target = tmp_path / 'data_map.json'
    spec = build_hot_path_l1_skeleton_spec(data_map_path=target)

    cast('Callable[[], None]', spec.steps[-1].fn)()

    payload = parse_json_mapping_text(target.read_text(encoding='utf-8'))
    assert payload['snapshot_time'] == DATA_MAP_SNAPSHOT_TIME


def test_hot_path_health_payload_uses_stable_snapshot_time() -> None:
    payload = _build_hot_path_health_payload()
    snapshot = cast('dict[str, object]', payload['data_map_snapshot'])

    assert snapshot['snapshot_time'] == HOT_PATH_HEALTH_SNAPSHOT_TIME
