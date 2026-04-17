"""Tests for data-map artifact IO convergence surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tools.data_map import app as data_map_app
from tools.data_map.scripts import generate_health_overrides
from tools.data_map.scripts import generate_snapshot

# ============================================================================
# Tests
# ============================================================================


def test_app_load_snapshot_uses_mapping_helper(monkeypatch, tmp_path: Path) -> None:
    snapshot_path = tmp_path / 'data_map.json'
    payload = {
        'snapshot_time': '2026-04-12T00:00:00Z',
        'datasets': [{'id': 'ds://market/minute_rt'}],
        'lineage': [],
    }
    write_json_mapping_file(snapshot_path, payload, ensure_parent=True)
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_PATH', str(snapshot_path))

    assert data_map_app._load_snapshot() == payload  # noqa: SLF001


def test_generate_health_overrides_main_writes_json_mapping(monkeypatch, tmp_path: Path) -> None:
    template_path = tmp_path / 'health_template.json'
    write_json_mapping_file(template_path, {'health_score': 77}, ensure_parent=True)
    monkeypatch.setattr(generate_health_overrides, 'REPO_ROOT', tmp_path)
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE', str(template_path))
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_HEALTH_DATASETS', 'ds://alpha,ds://beta')
    monkeypatch.setenv(
        'DI_EFFECT_DATA_MAP_HEALTH_OUT',
        'var/tools/data_map/health_overrides.json',
    )

    assert generate_health_overrides.main() == 0

    payload = load_json_mapping_file(tmp_path / 'var/tools/data_map/health_overrides.json')
    assert payload['ds://alpha']['health_score'] == 77
    assert payload['ds://beta']['health_score'] == 77


def test_generate_snapshot_load_health_overrides_uses_json_mapping(
    monkeypatch, tmp_path: Path
) -> None:
    overrides_path = tmp_path / 'health_overrides.json'
    write_json_mapping_file(
        overrides_path,
        {
            'ds://alpha': {'health_score': 88},
            'ds://ignored': 'bad',
        },
        ensure_parent=True,
    )
    monkeypatch.setattr(generate_snapshot, 'REPO_ROOT', tmp_path)
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_HEALTH_PATH', str(overrides_path))

    assert generate_snapshot._load_health_overrides() == {  # noqa: SLF001
        'ds://alpha': {'health_score': 88},
    }


def test_generate_snapshot_main_writes_json_document(monkeypatch, tmp_path: Path) -> None:
    output_dir = tmp_path / 'var' / 'tools' / 'data_map'
    monkeypatch.setattr(generate_snapshot, 'REPO_ROOT', tmp_path)
    monkeypatch.delenv('DI_EFFECT_DATA_MAP_HEALTH_PATH', raising=False)
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_OUT_DIR', str(output_dir))

    assert generate_snapshot.main() == 0

    payload = load_json_mapping_file(output_dir / 'data_map.json')
    assert payload['snapshot_time']
    assert isinstance(payload['datasets'], list)
    assert isinstance(payload['lineage'], list)
