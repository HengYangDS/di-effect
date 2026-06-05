"""Tests for packaged resource catalog generation runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.resource.catalog.generation.control as control
import di_effect_tooling.repo.resource.catalog.generation.entries as entries
import di_effect_tooling.repo.resource.catalog.generation.packs as packs
from di_effect_core.runtime.clock.frozen import FrozenClock
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_run_registry_writes_registry_and_lock_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    registry_kwargs = {}
    lock_kwargs = {}
    monkeypatch.setattr(control, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(control, 'load_pack_specs', lambda _packs_root: ([{'id': 'pack-a'}], []))
    monkeypatch.setattr(
        control,
        '_collect_registry_data',
        lambda _packs, _registry_path: ([{'uri': 'ddb://demo/thing'}], {'pack-a': '1.0.0'}, []),
    )

    def _fake_registry_payload(*args: object, **kwargs: object) -> dict[str, str]:
        del args
        registry_kwargs.update(kwargs)
        return {'kind': 'registry'}

    def _fake_lock_payload(*args: object, **kwargs: object) -> dict[str, str]:
        del args
        lock_kwargs.update(kwargs)
        return {'kind': 'lock'}

    monkeypatch.setattr(
        control,
        'build_resource_registry_payload',
        _fake_registry_payload,
    )
    monkeypatch.setattr(
        control,
        'build_resource_lock_payload',
        _fake_lock_payload,
    )
    monkeypatch.setattr(
        control, 'build_pack_sources_payload', lambda *_args, **_kwargs: {'pack-a': []}
    )
    monkeypatch.setattr(control, 'render_catalog_payload', lambda payload: payload['kind'] + '\n')

    exit_code = control.run_registry(
        TestNamespace(
            packs_root='resources/packs',
            registry='resources/registry/resources.json',
            lock='resources/locks/release.lock.json',
            release='local',
            check=False,
        ),
        clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0),
    )

    assert exit_code == 0
    assert registry_kwargs['generated_at'] == '2023-11-14T22:13:20Z'
    assert lock_kwargs['generated_at'] == '2023-11-14T22:13:20Z'
    assert (tmp_path / 'resources' / 'registry' / 'resources.json').read_text(
        encoding='utf-8'
    ) == 'registry\n'
    assert (tmp_path / 'resources' / 'locks' / 'release.lock.json').read_text(
        encoding='utf-8'
    ) == 'lock\n'
    assert capsys.readouterr().out.splitlines() == [
        f'Wrote registry: {tmp_path / "resources" / "registry" / "resources.json"}',
        f'Wrote lock: {tmp_path / "resources" / "locks" / "release.lock.json"}',
    ]


def test_run_registry_check_emits_canonical_refresh_command(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    registry_path = tmp_path / 'resources' / 'registry' / 'resources.json'
    lock_path = tmp_path / 'resources' / 'locks' / 'release.lock.json'

    monkeypatch.setattr(control, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(control, 'load_pack_specs', lambda _packs_root: ([{'id': 'pack-a'}], []))
    monkeypatch.setattr(
        control,
        '_collect_registry_data',
        lambda _packs, _registry_path: ([{'uri': 'ddb://demo/thing'}], {'pack-a': '1.0.0'}, []),
    )
    monkeypatch.setattr(
        control, 'build_resource_registry_payload', lambda *args, **kwargs: {'kind': 'registry'}
    )
    monkeypatch.setattr(
        control, 'build_resource_lock_payload', lambda *args, **kwargs: {'kind': 'lock'}
    )
    monkeypatch.setattr(
        control, 'build_pack_sources_payload', lambda *_args, **_kwargs: {'pack-a': []}
    )
    monkeypatch.setattr(control, 'render_catalog_payload', lambda payload: payload['kind'] + '\n')
    monkeypatch.setattr(control, 'load_generated_at', lambda _path: '2026-04-19T00:00:00Z')
    registry_path.parent.mkdir(parents=True)
    lock_path.parent.mkdir(parents=True)
    registry_path.write_text('stale\n', encoding='utf-8')
    lock_path.write_text('stale\n', encoding='utf-8')

    exit_code = control.run_registry(
        TestNamespace(
            packs_root='resources/packs',
            registry=registry_path.as_posix(),
            lock=lock_path.as_posix(),
            release='local',
            check=True,
        )
    )

    assert exit_code == 1
    emitted = capsys.readouterr().out.splitlines()
    assert emitted[-1] == (
        'Run di-effect repo check resources registry to refresh registry and lock.'
    )


def test_parse_manifest_rejects_retired_scripts_root(tmp_path: Path) -> None:
    pack_dir = tmp_path / 'examples'
    pack_dir.mkdir()

    with pytest.raises(
        ValueError,
        match='manifest.scripts_root is retired; place resources directly under type roots',
    ):
        packs.parse_manifest(
            pack_dir,
            {
                'name': 'examples',
                'org': 'di-effect',
                'version': '1.0.0',
                'root': '.',
                'scripts_root': 'scripts',
                'types': ['sql'],
            },
            pack_dir / 'manifest.toml',
        )


def test_collect_pack_entries_rejects_retired_scripts_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pack_root = tmp_path / 'examples'
    (pack_root / 'scripts').mkdir(parents=True)

    monkeypatch.setattr(entries, 'load_pack_metadata_payload', lambda _root: {})
    monkeypatch.setattr(entries, 'extract_catalog_metadata_overrides', lambda _metadata: ({}, []))

    collected, errors = entries.collect_pack_entries(
        packs.PackSpec(
            name='examples',
            root_path=pack_root,
            types=['sql'],
            owners=[],
            tags=[],
            org='di-effect',
            version='1.0.0',
            registry=None,
            manifest_path=pack_root / 'manifest.toml',
        )
    )

    assert collected == []
    assert errors == [f'examples: retired scripts root present: {pack_root / "scripts"}']
