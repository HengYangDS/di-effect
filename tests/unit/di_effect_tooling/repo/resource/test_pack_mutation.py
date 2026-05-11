"""Tests for resource pack mutation helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.resource.packs.mutation as mutation_module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_resource_add_refreshes_registry(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pack_dir = tmp_path / 'packs' / 'examples'
    pack_dir.mkdir(parents=True, exist_ok=True)
    captured = {}

    monkeypatch.setattr(mutation_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        mutation_module,
        'resolve_repo_path',
        lambda root, value: (root / value).resolve(),
    )
    monkeypatch.setattr(
        mutation_module,
        'load_manifest_payload',
        lambda _pack_dir: ({}, None),
    )
    monkeypatch.setattr(
        mutation_module,
        '_build_relpath',
        lambda _args: str(Path('sql') / 'common' / 'demo.sql'),
    )
    monkeypatch.setattr(mutation_module, '_resolve_stub', lambda _type, _content: '-- stub\n')
    silence_emit_lines(monkeypatch, mutation_module)

    def _fake_run_registry(args: object) -> int:  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(mutation_module, 'run_registry', _fake_run_registry)

    code = mutation_module.run_resource_add(
        TestNamespace(
            name='demo',
            resource_type='sql',
            pack='examples',
            scope='examples',
            domain=[],
            dialect=None,
            version='v1',
            filename=None,
            content=None,
            overwrite=False,
            no_lock=False,
            packs_root='packs',
            registry='resources/registry/resources.json',
            lock='resources/locks/release.lock.json',
            release='local',
        )
    )

    assert code == 0
    assert (pack_dir / 'sql' / 'common' / 'demo.sql').read_text(encoding='utf-8') == '-- stub\n'
    args = captured['args']
    assert args.packs_root == 'packs'
    assert args.registry == 'resources/registry/resources.json'
    assert args.lock == 'resources/locks/release.lock.json'
    assert args.release == 'local'
    assert args.check is False


def test_run_resource_add_rejects_retired_scripts_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pack_dir = tmp_path / 'packs' / 'examples'
    (pack_dir / 'scripts').mkdir(parents=True, exist_ok=True)
    emitted = capture_emit_lines(monkeypatch, mutation_module)

    monkeypatch.setattr(mutation_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        mutation_module,
        'resolve_repo_path',
        lambda root, value: (root / value).resolve(),
    )
    monkeypatch.setattr(
        mutation_module,
        'load_manifest_payload',
        lambda _pack_dir: ({}, None),
    )

    code = mutation_module.run_resource_add(
        TestNamespace(
            name='demo',
            resource_type='sql',
            pack='examples',
            scope='examples',
            domain=[],
            dialect=None,
            version='v1',
            filename=None,
            content=None,
            overwrite=False,
            no_lock=False,
            packs_root='packs',
            registry='resources/registry/resources.json',
            lock='resources/locks/release.lock.json',
            release='local',
        )
    )

    assert code == 1
    assert emitted == [f'ERROR: retired scripts root present: {pack_dir / "scripts"}']


def test_run_resource_init_pack_creates_type_roots_and_manifest_without_scripts_root(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(mutation_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        mutation_module,
        'resolve_repo_path',
        lambda root, value: (root / value).resolve(),
    )
    silence_emit_lines(monkeypatch, mutation_module)

    exit_code = mutation_module.run_resource_init_pack(
        TestNamespace(
            name='demo-pack',
            org='di-effect',
            version='1.0.0',
            description='Demo pack.',
            types=['sql', 'ddb', 'config'],
            owners=['team-a'],
            tags=['demo'],
            registry='resources/registry/resources.json',
            packs_root='resources/packs',
            with_metadata=False,
            overwrite=False,
        )
    )

    pack_dir = tmp_path / 'resources' / 'packs' / 'demo-pack'
    assert exit_code == 0
    assert (pack_dir / 'sql').is_dir()
    assert (pack_dir / 'ddb').is_dir()
    assert (pack_dir / 'config').is_dir()
    manifest_toml = (pack_dir / 'manifest.toml').read_text(encoding='utf-8')
    manifest_json = (pack_dir / 'manifest.json').read_text(encoding='utf-8')
    assert 'scripts_root' not in manifest_toml
    assert 'scripts_root' not in manifest_json
