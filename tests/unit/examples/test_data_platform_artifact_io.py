"""Tests for data platform shared artifact IO surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import examples.solutions.data_platform._shared._artifact_io as _artifact_io
import examples.solutions.data_platform._shared._data_map_health as _data_map_health
from tests._json import parse_json_mapping_text
from tests._json import parse_jsonl_text

# ============================================================================
# Tests
# ============================================================================


def test_write_json_and_jsonl_use_canonical_json_helpers(tmp_path: Path) -> None:
    json_target = _artifact_io.write_json(
        tmp_path / 'artifacts' / 'sample.json',
        {'b': 2, 'a': 1},
    )
    jsonl_target = _artifact_io.write_jsonl(
        tmp_path / 'artifacts' / 'sample.jsonl',
        [{'b': 2, 'a': 1}, {'a': 3}],
    )

    assert parse_json_mapping_text(json_target.read_text(encoding='utf-8')) == {'b': 2, 'a': 1}
    assert parse_jsonl_text(jsonl_target.read_text(encoding='utf-8')) == [
        {'b': 2, 'a': 1},
        {'a': 3},
    ]
    assert not json_target.read_text(encoding='utf-8').startswith('\ufeff')
    assert not jsonl_target.read_text(encoding='utf-8').startswith('\ufeff')


def test_write_data_map_snapshot_creates_parent_and_writes_mapping(tmp_path: Path) -> None:
    snapshot = {
        'snapshot_time': '2026-04-12T00:00:00Z',
        'datasets': [{'id': 'ds://market/minute_rt'}],
        'lineage': [],
    }

    target = _data_map_health.write_data_map_snapshot(
        tmp_path / 'nested' / 'data_map.json',
        snapshot,
    )

    assert parse_json_mapping_text(target.read_text(encoding='utf-8')) == snapshot
    assert not target.read_text(encoding='utf-8').startswith('\ufeff')
