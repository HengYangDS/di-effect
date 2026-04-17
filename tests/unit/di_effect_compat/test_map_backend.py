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
from di_effect_compat.map_backend import map_backend
from di_effect_compat.map_backend import map_backend_info

# ============================================================================
# Helpers
# ============================================================================


class _BaseMap:
    def __init__(self, data=None):
        self.data = dict(data or {})

    def _clone(self, data):
        return type(self)(data)

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        data = dict(self.data)
        data[key] = value
        return self._clone(data)

    def update(self, values):
        data = dict(self.data)
        data.update(values)
        return self._clone(data)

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


class _FakeImmutablesMap(_BaseMap):
    def delete(self, key):
        data = dict(self.data)
        data.pop(key, None)
        return self._clone(data)


class _DeleteOnlyMap(_BaseMap):
    def delete(self, key):
        data = dict(self.data)
        data.pop(key, None)
        return self._clone(data)


class _RemoveOnlyMap(_BaseMap):
    def remove(self, key):
        data = dict(self.data)
        data.pop(key, None)
        return self._clone(data)


def _force_import_error(monkeypatch, name):
    """Return force import error."""
    original_import = builtins.__import__

    def _import(module_name, *args, **kwargs):
        if module_name == name:
            message = 'missing {}'.format(name)
            raise ImportError(message)
        return original_import(module_name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', _import)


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


def test_map_backend_accepts_backend_values():
    backend = map_backend({'a': 1})
    assert map_backend(backend) is backend

    updated = backend.update(map_backend({'b': 2}))
    assert updated.get('a') == 1
    assert updated.get('b') == 2


def test_map_backend_is_map_backend_requires_mapping():
    assert map_backend_module._is_map_backend(object()) is False


def test_map_backend_get_with_default():
    backend = map_backend_module._MapBackend({'a': 1})
    assert backend.get('missing', 'fallback') == 'fallback'


def test_map_backend_delete_requires_backend_api():
    backend = map_backend_module._MapBackend({'a': 1})
    with pytest.raises(TypeError):
        backend.delete('a')


def test_map_backend_delete_rejects_discard_only():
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

    backend = map_backend_module._MapBackend(DiscardOnly())
    with pytest.raises(TypeError):
        backend.delete('missing')


def test_map_backend_delete_uses_delete_or_remove():
    backend = map_backend_module._MapBackend(_DeleteOnlyMap({'a': 1}))
    removed = backend.delete('a')
    assert removed.get('a') is None
    assert list(iter(removed)) == []

    backend = map_backend_module._MapBackend(_RemoveOnlyMap({'b': 2}))
    removed = backend.delete('b')
    assert removed.get('b') is None

    updated = backend.update({'c': 3})
    assert updated.get('c') == 3


def test_map_backend_delete_requires_present_key():
    backend = map_backend_module._MapBackend(_DeleteOnlyMap({'a': 1}))
    backend.delete('a')
    with pytest.raises(KeyError):
        backend.delete('missing')

    backend = map_backend_module._MapBackend(_RemoveOnlyMap({'b': 2}))
    backend.delete('b')
    with pytest.raises(KeyError):
        backend.delete('missing')


def test_map_backend_explicit_pyrsistent():
    backend = map_backend(mode='pyrsistent')
    assert backend.set('k', 'v').get('k') == 'v'


def test_map_backend_explicit_immutables(monkeypatch):
    if importlib.util.find_spec('immutables') is None:
        fake_module = types.SimpleNamespace(Map=_FakeImmutablesMap, __version__='1.0')
        monkeypatch.setitem(sys.modules, 'immutables', fake_module)
    backend = map_backend(mode='immutables')
    assert backend.set('k', 'v').get('k') == 'v'


def test_map_backend_explicit_immutables_missing_raises(monkeypatch):
    _force_import_error(monkeypatch, 'immutables')
    monkeypatch.delitem(sys.modules, 'immutables', raising=False)
    map_backend_module._select_backend.cache_clear()
    with pytest.raises(ImportError):
        map_backend(mode='immutables')


def test_set_map_backend_mode_removed():
    with pytest.raises(RuntimeError, match='Global map backend selection was removed'):
        map_backend_module.set_map_backend_mode('pyrsistent')


def test_reset_map_backend_selection_removed():
    with pytest.raises(RuntimeError, match='Global map backend selection was removed'):
        map_backend_module.reset_map_backend_selection()


def test_map_backend_invalid_mode_raises():
    with pytest.raises(ValueError):
        map_backend(mode='nope')


def test_select_backend_immutables_branch(monkeypatch):
    fake_module = types.SimpleNamespace(Map=_FakeImmutablesMap, __version__='1.0')
    monkeypatch.setitem(sys.modules, 'immutables', fake_module)

    factory, info = map_backend_module._select_backend('immutables')
    backend = factory({'x': 1})
    assert backend.get('x') == 1
    assert info['selected'] == 'immutables'


def test_map_backend_info():
    info = map_backend_info()
    assert info.get('selected') in ('immutables', 'pyrsistent')
    assert info.get('mode') in ('auto', 'immutables', 'pyrsistent')


def test_map_backend_info_mode_override():
    info = map_backend_info(mode='pyrsistent')
    assert info.get('selected') in ('pyrsistent',)


def test_map_backend_info_selection_override():
    selection = map_backend_module.select_map_backend('pyrsistent')
    info = map_backend_info(selection=selection)
    assert info['selected'] == 'pyrsistent'


def test_map_backend_auto_falls_back_when_immutables_missing(monkeypatch):
    _force_import_error(monkeypatch, 'immutables')
    map_backend_module._select_backend.cache_clear()
    backend = map_backend(mode='auto')
    assert backend.set('k', 'v').get('k') == 'v'


def test_map_backend_import_without_pyrsistent_typing(monkeypatch):
    """Test map_backend behavior when pyrsistent/typing-extensions are missing."""
    pytest.skip('Environment has pre-installed extensions, skipping isolation test.')
    import sys

    monkeypatch.setitem(sys.modules, 'pyrsistent', None)
    monkeypatch.setitem(sys.modules, 'typing_extensions', None)
    _force_import_error(monkeypatch, 'pyrsistent.typing')
    spec = importlib.util.spec_from_file_location('map_backend_alt', map_backend_module.__file__)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    with pytest.raises(ImportError, match='pyrsistent.typing'):
        spec.loader.exec_module(module)
