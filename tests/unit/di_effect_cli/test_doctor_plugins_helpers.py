"""Tests for doctor plugin helper utilities."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_cli.doctor import plugins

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

    monkeypatch.setattr(plugins, 'entry_points', lambda: Dummy())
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

    monkeypatch.setattr(plugins, 'entry_points', lambda: Dummy())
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
    plugins._write_plugin_snapshot([])


def test_write_plugin_snapshot_oserror(monkeypatch, tmp_path):
    monkeypatch.setattr(plugins, '_resolve_evidence_dir', lambda: tmp_path)
    monkeypatch.setattr(
        plugins.Path, 'write_text', lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError('boom'))
    )
    plugins._write_plugin_snapshot([{'name': 'demo'}])
