"""Tests for MapBackend selection and semantics."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import importlib.util
import sys
import types

import pytest

import di_effect_compat.map_backend as map_backend_module
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import map_backend
from di_effect_compat.map_backend import map_backend_info

# ============================================================================
# Tests
# ============================================================================


def test_map_backend_semantics():
    backend = map_backend()
    assert backend.get('missing') is None
    with pytest.raises(KeyError):
        _ = backend['missing']

    updated = backend.set('a', 1)
    assert backend.get('a') is None
    assert updated.get('a') == 1
    assert updated['a'] == 1
    assert 'a' in updated
    assert len(updated) == 1
    assert dict(updated.items()) == {'a': 1}

    assert set(iter(updated)) == {'a'}
    assert updated.to_dict() == {'a': 1}

    removed = updated.delete('a')
    assert 'a' not in removed

    with pytest.raises(KeyError):
        removed.delete('missing')


def test_map_backend_delete_requires_backend_api():
    backend = MapBackend({'a': 1})
    with pytest.raises(TypeError):
        backend.delete('a')


def test_map_backend_info():
    info = map_backend_info()
    assert info.get('selected') in ('immutables', 'pyrsistent')
    assert info.get('mode') in ('auto', 'immutables', 'pyrsistent')


def test_map_backend_explicit_pyrsistent():
    backend = map_backend(mode='pyrsistent')
    assert backend.set('k', 'v').get('k') == 'v'


def test_map_backend_explicit_immutables(monkeypatch):
    class FakeMap:
        def __init__(self, data=None):
            self.data = dict(data or {})

        def get(self, key, default=None):
            return self.data.get(key, default)

        def set(self, key, value):
            data = dict(self.data)
            data[key] = value
            return FakeMap(data)

        def delete(self, key):
            data = dict(self.data)
            data.pop(key, None)
            return FakeMap(data)

        def update(self, values):
            data = dict(self.data)
            data.update(values)
            return FakeMap(data)

        def items(self):
            return list(self.data.items())

        def __contains__(self, key):
            return key in self.data

        def __getitem__(self, key):
            return self.data[key]

        def __iter__(self):
            return iter(self.data)

        def __len__(self):
            return len(self.data)

    if importlib.util.find_spec('immutables') is None:
        fake_module = types.SimpleNamespace(Map=FakeMap, __version__='1.0')
        monkeypatch.setitem(sys.modules, 'immutables', fake_module)
    backend = map_backend(mode='immutables')
    assert backend.set('k', 'v').get('k') == 'v'


def test_map_backend_invalid_mode_raises():
    with pytest.raises(ValueError):
        map_backend(mode='nope')


def test_map_backend_explicit_immutables_missing_raises(monkeypatch):
    original_import = builtins.__import__

    def _import(name, *args, **kwargs):
        if name == 'immutables':
            raise ImportError('missing immutables')
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', _import)
    with pytest.raises(ImportError):
        map_backend(mode='immutables')


def test_map_backend_invalid_mode():
    with pytest.raises(ValueError):
        map_backend(mode='invalid')


def test_map_backend_immutables_import_error(monkeypatch):
    original_import = builtins.__import__

    def _import(name, *args, **kwargs):
        if name == 'immutables':
            raise ImportError('missing immutables')
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', _import)
    with pytest.raises(ImportError):
        map_backend(mode='immutables')


def test_map_backend_delete_discards_when_supported():
    class DiscardOnly:
        def discard(self, key):
            return self

        def get(self, key, default=None):
            return default

        def set(self, key, value):
            return self

        def update(self, values):
            return self

        def items(self):
            return []

        def __contains__(self, key):
            return False

        def __getitem__(self, key):
            raise KeyError(key)

        def __iter__(self):
            return iter(())

        def __len__(self):
            return 0

    backend = MapBackend(DiscardOnly())
    removed = backend.delete('missing')
    assert isinstance(removed, MapBackend)


def test_map_backend_delete_uses_delete_or_remove():
    class DeleteOnly:
        def __init__(self, data=None):
            self.data = dict(data or {})

        def delete(self, key):
            data = dict(self.data)
            data.pop(key, None)
            return DeleteOnly(data)

        def get(self, key, default=None):
            return self.data.get(key, default)

        def set(self, key, value):
            data = dict(self.data)
            data[key] = value
            return DeleteOnly(data)

        def update(self, values):
            data = dict(self.data)
            data.update(values)
            return DeleteOnly(data)

        def items(self):
            return list(self.data.items())

        def __contains__(self, key):
            return key in self.data

        def __getitem__(self, key):
            return self.data[key]

        def __iter__(self):
            return iter(self.data)

        def __len__(self):
            return len(self.data)

    class RemoveOnly(DeleteOnly):
        def remove(self, key):
            data = dict(self.data)
            data.pop(key, None)
            return RemoveOnly(data)

    backend = MapBackend(DeleteOnly({'a': 1}))
    removed = backend.delete('a')
    assert removed.get('a') is None
    assert list(iter(removed)) == []

    backend = MapBackend(RemoveOnly({'b': 2}))
    removed = backend.delete('b')
    assert removed.get('b') is None

    updated = backend.update({'c': 3})
    assert updated.get('c') == 3


def test_map_backend_delete_prefers_remove_when_no_delete():
    class RemoveOnly:
        def __init__(self, data=None):
            self.data = dict(data or {})

        def remove(self, key):
            data = dict(self.data)
            data.pop(key, None)
            return RemoveOnly(data)

        def get(self, key, default=None):
            return self.data.get(key, default)

        def set(self, key, value):
            data = dict(self.data)
            data[key] = value
            return RemoveOnly(data)

        def update(self, values):
            data = dict(self.data)
            data.update(values)
            return RemoveOnly(data)

        def items(self):
            return list(self.data.items())

        def __contains__(self, key):
            return key in self.data

        def __getitem__(self, key):
            return self.data[key]

        def __iter__(self):
            return iter(self.data)

        def __len__(self):
            return len(self.data)

    backend = MapBackend(RemoveOnly({'a': 1}))
    removed = backend.delete('a')
    assert removed.get('a') is None


def test_select_backend_immutables_branch(monkeypatch):
    class FakeMap:
        def __init__(self, data=None):
            self.data = dict(data or {})

        def get(self, key, default=None):
            return self.data.get(key, default)

        def set(self, key, value):
            data = dict(self.data)
            data[key] = value
            return FakeMap(data)

        def delete(self, key):
            data = dict(self.data)
            data.pop(key, None)
            return FakeMap(data)

        def update(self, values):
            data = dict(self.data)
            data.update(values)
            return FakeMap(data)

        def items(self):
            return list(self.data.items())

        def __contains__(self, key):
            return key in self.data

        def __getitem__(self, key):
            return self.data[key]

        def __iter__(self):
            return iter(self.data)

        def __len__(self):
            return len(self.data)

    fake_module = types.SimpleNamespace(Map=FakeMap, __version__='1.0')
    monkeypatch.setitem(sys.modules, 'immutables', fake_module)

    factory, info = map_backend_module._select_backend('immutables')
    backend = factory({'x': 1})
    assert backend.get('x') == 1
    assert info['selected'] == 'immutables'


def test_map_backend_info_bootstrap(monkeypatch):
    monkeypatch.setattr(map_backend_module, '_BACKEND_FACTORY', None)
    monkeypatch.setattr(map_backend_module, '_BACKEND_INFO', None)
    info = map_backend_info()
    assert info.get('selected') in ('immutables', 'pyrsistent')


def test_map_backend_auto_uses_cached_factory(monkeypatch):
    monkeypatch.setattr(map_backend_module, '_BACKEND_FACTORY', None)
    monkeypatch.setattr(map_backend_module, '_BACKEND_INFO', None)
    first = map_backend()
    assert map_backend_module._BACKEND_FACTORY is not None
    second = map_backend()
    assert first.set('k', 'v').get('k') == 'v'
    assert second.set('k2', 'v2').get('k2') == 'v2'


def test_map_backend_info_uses_cached_info(monkeypatch):
    monkeypatch.setattr(map_backend_module, '_BACKEND_FACTORY', None)
    monkeypatch.setattr(map_backend_module, '_BACKEND_INFO', None)
    info = map_backend_info()
    cached = map_backend_info()
    assert info == cached


def test_map_backend_auto_falls_back_when_immutables_missing(monkeypatch):
    original_import = builtins.__import__

    def _import(name, *args, **kwargs):
        if name == 'immutables':
            raise ImportError('missing immutables')
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', _import)
    monkeypatch.setattr(map_backend_module, '_BACKEND_FACTORY', None)
    monkeypatch.setattr(map_backend_module, '_BACKEND_INFO', None)
    backend = map_backend(mode='auto')
    assert backend.set('k', 'v').get('k') == 'v'


def test_map_backend_import_without_pyrsistent_typing(monkeypatch):
    original_import = builtins.__import__

    def _import(name, *args, **kwargs):
        if name == 'pyrsistent.typing':
            raise ImportError('missing')
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', _import)
    spec = importlib.util.spec_from_file_location('map_backend_alt', map_backend_module.__file__)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    with pytest.raises(ImportError, match='pyrsistent.typing'):
        spec.loader.exec_module(module)
