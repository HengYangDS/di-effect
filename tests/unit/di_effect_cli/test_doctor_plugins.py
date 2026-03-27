"""Tests for ``di_effect_cli.doctor.plugins``."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_cli.doctor.plugins as plugins

# ============================================================================
# Tests
# ============================================================================


def test_iter_entry_points_handles_exception(monkeypatch):
    def _raise():
        raise AttributeError('boom')

    monkeypatch.setattr(plugins, 'entry_points', _raise)
    assert list(plugins._iter_entry_points('demo')) == []


def test_iter_entry_points_select(monkeypatch):
    class Dummy:
        def select(self, *, group):
            return [group]

    monkeypatch.setattr(plugins, 'entry_points', Dummy)
    assert list(plugins._iter_entry_points('demo')) == ['demo']


def test_iter_entry_points_dict(monkeypatch):
    monkeypatch.setattr(plugins, 'entry_points', lambda: {'demo': ['x']})
    assert list(plugins._iter_entry_points('demo')) == ['x']


def test_iter_entry_points_iterable(monkeypatch):
    class Dummy:
        def __init__(self, group):
            self.group = group

    monkeypatch.setattr(plugins, 'entry_points', lambda: [Dummy('demo'), Dummy('other')])
    assert len(list(plugins._iter_entry_points('demo'))) == 1


def test_iter_entry_points_type_error(monkeypatch):
    class Dummy:
        def __iter__(self):
            raise TypeError('bad')

    monkeypatch.setattr(plugins, 'entry_points', Dummy)
    assert list(plugins._iter_entry_points('demo')) == []


def test_entrypoint_details_module_and_dist_metadata():
    class DummyDist:
        def __init__(self):
            self.name = None
            self.version = '1.2.3'
            self.metadata = {'Name': 'demo-dist'}

    class DummyEp:
        module = 'alpha'
        attr = 'app'
        dist = DummyDist()

    value, name, version = plugins._entrypoint_details(DummyEp())
    assert value == 'alpha:app'
    assert name == 'demo-dist'
    assert version == '1.2.3'


def test_entrypoint_details_module_only():
    class DummyEp:
        module = 'alpha'
        attr = None
        dist = None

    value, name, version = plugins._entrypoint_details(DummyEp())
    assert value == 'alpha'
    assert name is None
    assert version is None


def test_entrypoint_details_metadata_error():
    class DummyDist:
        name = None
        version = '9.9.9'

        @property
        def metadata(self):
            raise AttributeError('boom')

    class DummyEp:
        module = 'alpha'
        attr = 'app'
        dist = DummyDist()

    value, name, version = plugins._entrypoint_details(DummyEp())
    assert value == 'alpha:app'
    assert name is None
    assert version == '9.9.9'


def test_resolve_manifest_none():
    assert plugins._resolve_manifest(None) is None


def test_resolve_manifest_attr_mapping():
    class Dummy:
        manifest = {'name': 'demo', 'plugin_type': 'doctor'}

    payload = plugins._resolve_manifest(Dummy())
    assert payload['name'] == 'demo'


def test_resolve_manifest_error():
    class Dummy:
        def manifest(self):
            raise ValueError('boom')

    assert plugins._resolve_manifest(Dummy()) is None


def test_coerce_plugin_callable_error():
    def bad():
        raise ValueError('boom')

    typer = pytest.importorskip('typer')
    assert plugins._coerce_plugin(bad, typer) is None


def test_coerce_plugin_callable_returns_typer():
    typer = pytest.importorskip('typer')

    def build():
        return typer.Typer()

    assert isinstance(plugins._coerce_plugin(build, typer), typer.Typer)


def test_coerce_plugin_callable_returns_non_typer():
    typer = pytest.importorskip('typer')

    def build():
        return object()

    assert plugins._coerce_plugin(build, typer) is None


def test_resolve_evidence_dir_env(monkeypatch, tmp_path):
    monkeypatch.setenv('DI_EFFECT_EVIDENCE_DIR', str(tmp_path))
    assert plugins._resolve_evidence_dir() == Path(str(tmp_path))


def test_resolve_evidence_dir_var(monkeypatch, tmp_path):
    monkeypatch.delenv('DI_EFFECT_EVIDENCE_DIR', raising=False)
    var_dir = tmp_path / 'var'
    var_dir.mkdir()
    monkeypatch.chdir(tmp_path)
    assert plugins._resolve_evidence_dir() == var_dir / 'evidence'


def test_resolve_evidence_dir_none(monkeypatch, tmp_path):
    monkeypatch.delenv('DI_EFFECT_EVIDENCE_DIR', raising=False)
    monkeypatch.chdir(tmp_path)
    assert plugins._resolve_evidence_dir() is None


def test_write_plugin_snapshot_no_evidence(monkeypatch):
    monkeypatch.setattr(plugins, '_resolve_evidence_dir', lambda: None)
    plugins.write_plugin_snapshot([])


def test_write_plugin_snapshot_oserror(monkeypatch, tmp_path):
    monkeypatch.setattr(plugins, '_resolve_evidence_dir', lambda: tmp_path)
    monkeypatch.setattr(
        plugins.Path, 'write_text', lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError('boom'))
    )
    plugins.write_plugin_snapshot([{'name': 'demo'}])


def test_resolve_plugin_cache_enabled(monkeypatch):
    monkeypatch.delenv(plugins.PLUGIN_CACHE_ENV, raising=False)
    assert plugins._resolve_plugin_cache_enabled() is False
    monkeypatch.setenv(plugins.PLUGIN_CACHE_ENV, 'yes')
    assert plugins._resolve_plugin_cache_enabled() is True


def test_resolve_plugin_cache_path_env(monkeypatch, tmp_path):
    cache_path = tmp_path / 'cache.json'
    monkeypatch.setenv(plugins.PLUGIN_CACHE_PATH_ENV, str(cache_path))
    assert plugins._resolve_plugin_cache_path() == cache_path.resolve()


def test_resolve_plugin_cache_path_default(monkeypatch, tmp_path):
    monkeypatch.delenv(plugins.PLUGIN_CACHE_PATH_ENV, raising=False)
    monkeypatch.chdir(tmp_path)
    expected = (tmp_path / plugins.DEFAULT_PLUGIN_CACHE_PATH).resolve()
    assert plugins._resolve_plugin_cache_path() == expected


def test_load_plugin_cache_invalid_json(tmp_path):
    cache_path = tmp_path / 'cache.json'
    cache_path.write_text('{bad', encoding='utf-8')
    assert plugins._load_plugin_cache(cache_path) == {}


def test_load_plugin_cache_read_error(monkeypatch, tmp_path):
    cache_path = tmp_path / 'cache.json'

    def _raise(*_args, **_kwargs):
        raise OSError('boom')

    monkeypatch.setattr(plugins.Path, 'read_text', _raise)
    assert plugins._load_plugin_cache(cache_path) == {}


def test_load_plugin_cache_wrong_version(tmp_path):
    cache_path = tmp_path / 'cache.json'
    cache_path.write_text('{"version": 0, "entries": {"x": 1}}', encoding='utf-8')
    assert plugins._load_plugin_cache(cache_path) == {}


def test_load_plugin_cache_entries_not_mapping(tmp_path):
    cache_path = tmp_path / 'cache.json'
    cache_path.write_text('{"version": 1, "entries": []}', encoding='utf-8')
    assert plugins._load_plugin_cache(cache_path) == {}


def test_save_and_load_plugin_cache(tmp_path):
    cache_path = tmp_path / 'cache.json'
    entries = {'cli_plugins': {'fingerprint': 'abc', 'ok': True}}
    plugins._save_plugin_cache(cache_path, entries)
    assert plugins._load_plugin_cache(cache_path) == entries


def test_resolve_plugins_cache_context_enabled(monkeypatch, tmp_path):
    cache_path = tmp_path / 'cli_plugins.json'
    plugins._save_plugin_cache(cache_path, {})
    monkeypatch.setenv(plugins.PLUGIN_CACHE_ENV, '1')
    monkeypatch.setenv(plugins.PLUGIN_CACHE_PATH_ENV, str(cache_path))
    ctx = plugins.resolve_plugins_cache_context()
    assert ctx is not None
    assert ctx['path'] == cache_path.resolve()
    assert ctx['entries'] == {}


def test_plugins_cache_hit_and_update(tmp_path):
    cache_path = tmp_path / 'cache.json'
    cache_ctx = {'path': cache_path, 'entries': {}}
    assert plugins.plugins_cache_hit(cache_ctx, 'abc') is None
    plugins.update_plugins_cache(cache_ctx, 'abc', ok=True)
    loaded = plugins._load_plugin_cache(cache_path)
    assert loaded['cli_plugins']['fingerprint'] == 'abc'
    assert plugins.plugins_cache_hit({'entries': loaded}, 'abc') is not None


def test_entrypoint_origin_token(monkeypatch, tmp_path):
    target = tmp_path / 'demo.py'
    target.write_text('value = 1', encoding='utf-8')
    monkeypatch.setattr(
        importlib.util, 'find_spec', lambda _module: SimpleNamespace(origin=str(target))
    )
    token = plugins._entrypoint_origin_token('demo')
    assert token is not None
    assert str(target) in token


def test_entrypoint_origin_token_missing_module():
    assert plugins._entrypoint_origin_token(None) is None


def test_entrypoint_origin_token_find_spec_error(monkeypatch):
    def _raise(_module):
        raise ImportError('boom')

    monkeypatch.setattr(importlib.util, 'find_spec', _raise)
    assert plugins._entrypoint_origin_token('demo') is None


def test_entrypoint_origin_token_missing_origin(monkeypatch):
    monkeypatch.setattr(importlib.util, 'find_spec', lambda _module: SimpleNamespace(origin=None))
    assert plugins._entrypoint_origin_token('demo') is None


def test_entrypoint_origin_token_stat_error(monkeypatch, tmp_path):
    target = tmp_path / 'demo.py'
    monkeypatch.setattr(
        importlib.util, 'find_spec', lambda _module: SimpleNamespace(origin=str(target))
    )

    def _raise(*_args, **_kwargs):
        raise OSError('boom')

    monkeypatch.setattr(plugins.Path, 'stat', _raise)
    assert plugins._entrypoint_origin_token('demo') is None


def test_compute_plugins_fingerprint_stable(monkeypatch):
    class DummyEp:
        name = 'alpha'
        value = 'alpha:app'
        dist = None

    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: [DummyEp()])
    monkeypatch.setattr(plugins, '_entrypoint_origin_token', lambda _module: 'origin')
    first = plugins.compute_plugins_fingerprint()
    second = plugins.compute_plugins_fingerprint()
    assert first == second


def test_optional_callable_non_callable():
    assert plugins._optional_callable('nope', message='demo') is None


def test_register_plugins_emits_structured_warnings(monkeypatch):
    typer = pytest.importorskip('typer')
    added = []
    printed = {}

    class DummyApp:
        def add_typer(self, app, name=None):
            added.append((app, name))

    warning_app = typer.Typer()
    infos = [
        SimpleNamespace(
            status='loaded',
            app=warning_app,
            name='alpha',
            manifest_errors=[{'field': 'name', 'message': 'missing'}],
            message='manifest invalid',
        ),
        SimpleNamespace(
            status='invalid',
            app=None,
            name='beta',
            manifest_errors=None,
            message='did not return a Typer app',
        ),
    ]
    monkeypatch.setattr(plugins, '_inspect_plugins', lambda *_args, **_kwargs: infos)

    def _record_print(message, **kwargs):
        printed['message'] = message
        printed['kwargs'] = kwargs

    monkeypatch.setattr(plugins, 'rich_print', _record_print)
    plugins.register_plugins(DummyApp(), typer)

    assert added == [(warning_app, 'alpha')]
    assert 'Plugin Registration Warnings' in printed['message']
    assert 'Warnings' in printed['message']
    assert 'alpha: manifest invalid' in printed['message']
    assert 'beta: did not return a Typer app' in printed['message']
    assert printed['kwargs']['file'] is sys.stderr


def test_register_plugins_no_warnings(monkeypatch):
    typer = pytest.importorskip('typer')
    added = []

    class DummyApp:
        def add_typer(self, app, name=None):
            added.append((app, name))

    loaded_app = typer.Typer()
    infos = [
        SimpleNamespace(
            status='loaded',
            app=loaded_app,
            name='alpha',
            manifest_errors=None,
            message=None,
        )
    ]
    monkeypatch.setattr(plugins, '_inspect_plugins', lambda *_args, **_kwargs: infos)
    monkeypatch.setattr(
        plugins,
        'rich_print',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected print')),
    )

    plugins.register_plugins(DummyApp(), typer)
    assert added == [(loaded_app, 'alpha')]
