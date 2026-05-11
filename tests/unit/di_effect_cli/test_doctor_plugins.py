"""Tests for ``di_effect_cli.doctor.extensions.inspection``."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_cli.doctor.extensions.inspection as plugins
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


class _SelectableEntryPoints:
    def select(self, *, group: object) -> object:
        return [group]


class _BrokenEntryPoints:
    def __iter__(self) -> None:
        raise TypeError('bad')


class _MetadataErrorDistribution:
    name = None
    version = '9.9.9'

    @property
    def metadata(self) -> NoReturn:
        raise AttributeError('boom')


class _RecordingApp:
    def __init__(self) -> None:
        self.added = []

    def add_typer(self, app: object, name: object = None) -> None:
        self.added.append((app, name))


# ============================================================================
# Tests
# ============================================================================


def test_iter_entry_points_handles_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise() -> NoReturn:
        raise AttributeError('boom')

    monkeypatch.setattr(plugins, 'entry_points', _raise)
    assert list(plugins._iter_entry_points('demo')) == []


def test_iter_entry_points_select(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(plugins, 'entry_points', _SelectableEntryPoints)
    assert list(plugins._iter_entry_points('demo')) == ['demo']


def test_iter_entry_points_dict(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(plugins, 'entry_points', lambda: {'demo': ['x']})
    assert list(plugins._iter_entry_points('demo')) == ['x']


def test_iter_entry_points_iterable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        plugins,
        'entry_points',
        lambda: [TestNamespace(group='demo'), TestNamespace(group='other')],
    )
    assert len(list(plugins._iter_entry_points('demo'))) == 1


def test_iter_entry_points_type_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(plugins, 'entry_points', _BrokenEntryPoints)
    assert list(plugins._iter_entry_points('demo')) == []


def test_entrypoint_details_module_and_dist_metadata() -> None:
    value, name, version = plugins._entrypoint_details(
        TestNamespace(
            module='alpha',
            attr='app',
            dist=TestNamespace(name=None, version='1.2.3', metadata={'Name': 'demo-dist'}),
        )
    )
    assert value == 'alpha:app'
    assert name == 'demo-dist'
    assert version == '1.2.3'


def test_entrypoint_details_module_only() -> None:
    value, name, version = plugins._entrypoint_details(
        TestNamespace(module='alpha', attr=None, dist=None)
    )
    assert value == 'alpha'
    assert name is None
    assert version is None


def test_entrypoint_details_metadata_error() -> None:
    value, name, version = plugins._entrypoint_details(
        TestNamespace(module='alpha', attr='app', dist=_MetadataErrorDistribution())
    )
    assert value == 'alpha:app'
    assert name is None
    assert version == '9.9.9'


def test_resolve_manifest_none() -> None:
    assert plugins._resolve_manifest(None) is None


def test_resolve_manifest_attr_mapping() -> None:
    payload = plugins._resolve_manifest(
        TestNamespace(manifest={'name': 'demo', 'plugin_type': 'doctor'})
    )
    assert payload['name'] == 'demo'


def test_resolve_manifest_error() -> None:
    def _broken_manifest() -> NoReturn:
        raise ValueError('boom')

    assert plugins._resolve_manifest(TestNamespace(manifest=_broken_manifest)) is None


def test_coerce_plugin_callable_error() -> None:
    def bad() -> NoReturn:
        raise ValueError('boom')

    typer = pytest.importorskip('typer')
    assert plugins._coerce_plugin(bad, typer) is None


def test_coerce_plugin_callable_returns_typer() -> None:
    typer = pytest.importorskip('typer')

    def build() -> object:
        return typer.Typer()

    assert isinstance(plugins._coerce_plugin(build, typer), typer.Typer)


def test_coerce_plugin_callable_returns_non_typer() -> None:
    typer = pytest.importorskip('typer')

    def build() -> object:
        return object()

    assert plugins._coerce_plugin(build, typer) is None


def test_resolve_plugin_snapshot_path_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv('DI_EFFECT_EVIDENCE_DIR', str(tmp_path))
    assert plugins._resolve_plugin_snapshot_path() == tmp_path / plugins.PLUGIN_SNAPSHOT_NAME


def test_resolve_plugin_snapshot_path_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv('DI_EFFECT_EVIDENCE_DIR', raising=False)
    var_dir = tmp_path / 'var'
    var_dir.mkdir()
    monkeypatch.chdir(tmp_path)
    assert (
        plugins._resolve_plugin_snapshot_path()
        == (tmp_path / 'var' / 'reports' / 'system' / plugins.PLUGIN_SNAPSHOT_NAME).resolve()
    )


def test_resolve_plugin_snapshot_path_none(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv('DI_EFFECT_EVIDENCE_DIR', raising=False)
    monkeypatch.chdir(tmp_path)
    assert plugins._resolve_plugin_snapshot_path() is None


def test_write_plugin_snapshot_no_evidence(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(plugins, '_resolve_plugin_snapshot_path', lambda: None)
    plugins.write_plugin_snapshot([])


def test_write_plugin_snapshot_oserror(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        plugins,
        '_resolve_plugin_snapshot_path',
        lambda: tmp_path / 'reports' / 'system' / plugins.PLUGIN_SNAPSHOT_NAME,
    )
    monkeypatch.setattr(
        plugins.Path, 'write_text', lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError('boom'))
    )
    plugins.write_plugin_snapshot([{'name': 'demo'}])


def test_resolve_plugin_cache_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(plugins.PLUGIN_CACHE_ENV, raising=False)
    assert plugins._resolve_plugin_cache_enabled() is False
    monkeypatch.setenv(plugins.PLUGIN_CACHE_ENV, 'yes')
    assert plugins._resolve_plugin_cache_enabled() is True


def test_resolve_plugin_cache_path_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    cache_path = tmp_path / 'cache.json'
    monkeypatch.setenv(plugins.PLUGIN_CACHE_PATH_ENV, str(cache_path))
    assert plugins._resolve_plugin_cache_path() == cache_path.resolve()


def test_resolve_plugin_cache_path_default(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv(plugins.PLUGIN_CACHE_PATH_ENV, raising=False)
    monkeypatch.chdir(tmp_path)
    expected = (tmp_path / plugins.DEFAULT_PLUGIN_CACHE_PATH).resolve()
    assert plugins._resolve_plugin_cache_path() == expected


def test_load_plugin_cache_invalid_json(tmp_path: Path) -> None:
    cache_path = tmp_path / 'cache.json'
    cache_path.write_text('{bad', encoding='utf-8')
    assert plugins._load_plugin_cache(cache_path) == {}


def test_load_plugin_cache_read_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    cache_path = tmp_path / 'cache.json'

    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise OSError('boom')

    monkeypatch.setattr(plugins.Path, 'read_text', _raise)
    assert plugins._load_plugin_cache(cache_path) == {}


def test_load_plugin_cache_wrong_version(tmp_path: Path) -> None:
    cache_path = tmp_path / 'cache.json'
    cache_path.write_text('{"version": 0, "entries": {"x": 1}}', encoding='utf-8')
    assert plugins._load_plugin_cache(cache_path) == {}


def test_load_plugin_cache_entries_not_mapping(tmp_path: Path) -> None:
    cache_path = tmp_path / 'cache.json'
    cache_path.write_text('{"version": 1, "entries": []}', encoding='utf-8')
    assert plugins._load_plugin_cache(cache_path) == {}


def test_save_and_load_plugin_cache(tmp_path: Path) -> None:
    cache_path = tmp_path / 'cache.json'
    entries = {plugins.PLUGIN_CACHE_KEY: {'fingerprint': 'abc', 'ok': True}}
    plugins._save_plugin_cache(cache_path, entries)
    assert plugins._load_plugin_cache(cache_path) == entries


def test_resolve_plugins_cache_context_enabled(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    cache_path = tmp_path / plugins.PLUGIN_SNAPSHOT_NAME
    plugins._save_plugin_cache(cache_path, {})
    monkeypatch.setenv(plugins.PLUGIN_CACHE_ENV, '1')
    monkeypatch.setenv(plugins.PLUGIN_CACHE_PATH_ENV, str(cache_path))
    ctx = plugins.resolve_plugins_cache_context()
    assert ctx is not None
    assert ctx['path'] == cache_path.resolve()
    assert ctx['entries'] == {}


def test_plugins_cache_hit_and_update(tmp_path: Path) -> None:
    cache_path = tmp_path / 'cache.json'
    cache_ctx = {'path': cache_path, 'entries': {}}
    assert plugins.plugins_cache_hit(cache_ctx, 'abc') is None
    plugins.update_plugins_cache(cache_ctx, 'abc', ok=True)
    loaded = plugins._load_plugin_cache(cache_path)
    assert loaded[plugins.PLUGIN_CACHE_KEY]['fingerprint'] == 'abc'
    assert plugins.plugins_cache_hit({'entries': loaded}, 'abc') is not None


def test_entrypoint_origin_token(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    target = tmp_path / 'demo.py'
    target.write_text('value = 1', encoding='utf-8')
    monkeypatch.setattr(
        importlib.util, 'find_spec', lambda _module: TestNamespace(origin=str(target))
    )
    token = plugins._entrypoint_origin_token('demo')
    assert token is not None
    assert str(target) in token


def test_entrypoint_origin_token_missing_module() -> None:
    assert plugins._entrypoint_origin_token(None) is None


def test_entrypoint_origin_token_find_spec_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(_module: object) -> NoReturn:
        raise ImportError('boom')

    monkeypatch.setattr(importlib.util, 'find_spec', _raise)
    assert plugins._entrypoint_origin_token('demo') is None


def test_entrypoint_origin_token_missing_origin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(importlib.util, 'find_spec', lambda _module: TestNamespace(origin=None))
    assert plugins._entrypoint_origin_token('demo') is None


def test_entrypoint_origin_token_stat_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'demo.py'
    monkeypatch.setattr(
        importlib.util, 'find_spec', lambda _module: TestNamespace(origin=str(target))
    )

    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise OSError('boom')

    monkeypatch.setattr(plugins.Path, 'stat', _raise)
    assert plugins._entrypoint_origin_token('demo') is None


def test_compute_plugins_fingerprint_stable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        plugins,
        '_iter_entry_points',
        lambda _group: [TestNamespace(name='alpha', value='alpha:app', dist=None)],
    )
    monkeypatch.setattr(plugins, '_entrypoint_origin_token', lambda _module: 'origin')
    first = plugins.compute_plugins_fingerprint()
    second = plugins.compute_plugins_fingerprint()
    assert first == second


def test_optional_callable_non_callable() -> None:
    assert plugins._optional_callable('nope', message='demo') is None


def test_register_plugins_emits_structured_warnings(monkeypatch: pytest.MonkeyPatch) -> None:
    typer = pytest.importorskip('typer')
    printed = {}
    app = _RecordingApp()

    warning_app = typer.Typer()
    infos = [
        TestNamespace(
            status='loaded',
            app=warning_app,
            name='alpha',
            manifest_errors=[{'field': 'name', 'message': 'missing'}],
            message='manifest invalid',
        ),
        TestNamespace(
            status='invalid',
            app=None,
            name='beta',
            manifest_errors=None,
            message='did not return a Typer app',
        ),
    ]
    monkeypatch.setattr(plugins, 'inspect_plugins', lambda *_args, **_kwargs: infos)

    def _record_print(message: object, **kwargs: object) -> None:
        printed['message'] = message
        printed['kwargs'] = kwargs

    monkeypatch.setattr(plugins, 'rich_print', _record_print)
    plugins.register_plugins(app, typer)

    assert app.added == [(warning_app, 'alpha')]
    assert 'Plugin Registration Warnings' in printed['message']
    assert 'Warnings' in printed['message']
    assert 'alpha: manifest invalid' in printed['message']
    assert 'beta: did not return a Typer app' in printed['message']
    assert printed['kwargs']['file'] is sys.stderr


def test_register_plugins_no_warnings(monkeypatch: pytest.MonkeyPatch) -> None:
    typer = pytest.importorskip('typer')
    app = _RecordingApp()

    loaded_app = typer.Typer()
    infos = [
        TestNamespace(
            status='loaded',
            app=loaded_app,
            name='alpha',
            manifest_errors=None,
            message=None,
        )
    ]
    monkeypatch.setattr(plugins, 'inspect_plugins', lambda *_args, **_kwargs: infos)
    monkeypatch.setattr(
        plugins,
        'rich_print',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected print')),
    )

    plugins.register_plugins(app, typer)
    assert app.added == [(loaded_app, 'alpha')]
