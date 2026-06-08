"""Tests for data-map artifact IO convergence surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest

import di_effect_tooling.tools.data_map.generation.health_overrides as health_overrides
import di_effect_tooling.tools.data_map.generation.snapshot as snapshot
import di_effect_tooling.tools.data_map.service.app as data_map_app
from di_effect_core.runtime.clock.frozen import FrozenClock
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_app_load_snapshot_uses_mapping_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    snapshot_path = tmp_path / 'data_map.json'
    payload: dict[str, object] = {
        'snapshot_time': '2026-04-12T00:00:00Z',
        'datasets': [{'id': 'ds://market/minute_rt'}],
        'lineage': [],
    }
    write_json_mapping_file(snapshot_path, payload, ensure_parent=True)
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_PATH', str(snapshot_path))

    assert data_map_app._load_snapshot() == payload  # noqa: SLF001


def test_app_import_does_not_require_fastapi(monkeypatch: pytest.MonkeyPatch) -> None:
    def _missing_fastapi() -> object:
        raise ImportError('fastapi')

    monkeypatch.setattr(data_map_app, '_import_fastapi', _missing_fastapi)

    assert data_map_app._build_app() is None  # noqa: SLF001


def test_app_registers_data_map_route_when_fastapi_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    routes = []

    class _FakeFastAPI:
        def __init__(self, *, title: str) -> None:
            self.title = title

        def get(self, route: str) -> object:
            def _register(func: object) -> object:
                routes.append((route, func))
                return func

            return _register

    monkeypatch.setattr(
        data_map_app, '_import_fastapi', lambda: SimpleNamespace(FastAPI=_FakeFastAPI)
    )

    app = cast('_FakeFastAPI', data_map_app._build_app())  # noqa: SLF001

    assert app.title == 'di-effect data map'
    assert routes == [('/data-map', data_map_app._load_snapshot)]  # noqa: SLF001


def test_generate_health_overrides_main_writes_json_mapping(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    template_path = tmp_path / 'health_template.json'
    write_json_mapping_file(template_path, {'health_score': 77}, ensure_parent=True)
    monkeypatch.setattr(health_overrides, '_REPO_ROOT', tmp_path)
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE', str(template_path))
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_HEALTH_DATASETS', 'ds://alpha,ds://beta')
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_HEALTH_OUT', 'var/tools/data_map/health_overrides.json')

    assert health_overrides.main() == 0

    payload = load_json_mapping_file(tmp_path / 'var/tools/data_map/health_overrides.json')
    alpha = cast('dict[str, object]', payload['ds://alpha'])
    beta = cast('dict[str, object]', payload['ds://beta'])
    assert alpha['health_score'] == 77
    assert beta['health_score'] == 77


def test_generate_snapshot_load_health_overrides_uses_json_mapping(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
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
    monkeypatch.setattr(snapshot, '_REPO_ROOT', tmp_path)
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_HEALTH_PATH', str(overrides_path))

    assert snapshot._load_health_overrides() == {  # noqa: SLF001
        'ds://alpha': {'health_score': 88},
    }


def test_generate_snapshot_main_writes_json_document(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    output_dir = tmp_path / 'var' / 'tools' / 'data_map'
    monkeypatch.setattr(snapshot, '_REPO_ROOT', tmp_path)
    monkeypatch.delenv('DI_EFFECT_DATA_MAP_HEALTH_PATH', raising=False)
    monkeypatch.setenv('DI_EFFECT_DATA_MAP_OUT_DIR', str(output_dir))

    assert snapshot.main(clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0)) == 0

    payload = load_json_mapping_file(output_dir / 'data_map.json')
    assert payload['snapshot_time'] == '2023-11-14T22:13:20.500000+00:00'
    assert isinstance(payload['datasets'], list)
    assert isinstance(payload['lineage'], list)


def test_data_map_python_runtime_is_package_owned() -> None:
    owned_paths = {
        Path(health_overrides.__file__).as_posix(),
        Path(snapshot.__file__).as_posix(),
    }

    assert all('/di_effect_tooling/tools/data_map/' in path for path in owned_paths)
    assert all('/tools/data_map/bin/' not in path for path in owned_paths)
