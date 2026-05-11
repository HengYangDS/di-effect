"""Tests for portability import fallbacks."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import importlib
import importlib.util

import pytest

# ============================================================================
# Private Helpers
# ============================================================================


def _block_imports(
    monkeypatch: pytest.MonkeyPatch, blocked: object, blocked_fromlist: object = None
) -> None:
    original_import = builtins.__import__
    original_import_module = importlib.import_module
    blocked_fromlist = blocked_fromlist or {}

    def _import(
        name: object,
        globals: object = None,
        locals: object = None,
        fromlist: object = (),
        level: object = 0,
    ) -> object:
        if name in blocked:
            msg = f'missing {name}'
            raise ImportError(msg)
        for parent, items in blocked_fromlist.items():
            if name == parent and any(item in fromlist for item in items):
                msg = f'missing {parent}.{next(iter(items))}'
                raise ImportError(msg)
        return original_import(name, globals, locals, fromlist, level)

    def _import_module(name, package=None):
        if name in blocked:
            msg = 'missing {}'.format(name)
            raise ImportError(msg)
        return original_import_module(name, package)

    monkeypatch.setattr(builtins, '__import__', _import)
    monkeypatch.setattr(importlib, 'import_module', _import_module)


def _load_module(path: object, name: object) -> object:
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


# ============================================================================
# Tests
# ============================================================================


def test_cache_missing_backport_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    path = importlib.util.find_spec('di_effect_compat.runtime.cache').origin
    _block_imports(
        monkeypatch,
        blocked={'backports.cached_property'},
        blocked_fromlist={'functools': {'cached_property'}},
    )
    with pytest.raises(ImportError, match='backports.cached_property'):
        _load_module(path, 'cache_missing')


def test_metadata_missing_backport_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    path = importlib.util.find_spec('di_effect_compat.packaging.distribution').origin
    _block_imports(
        monkeypatch,
        blocked={'importlib.metadata', 'importlib_metadata'},
        blocked_fromlist={'importlib': {'metadata'}},
    )
    with pytest.raises(ImportError, match='importlib-metadata is required'):
        _load_module(path, 'metadata_missing')


def test_resources_missing_backport_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    path = importlib.util.find_spec('di_effect_compat.packaging.resources').origin
    _block_imports(
        monkeypatch,
        blocked={'importlib.resources', 'importlib_resources'},
        blocked_fromlist={'importlib': {'resources'}},
    )
    with pytest.raises(ImportError, match='importlib-resources is required'):
        _load_module(path, 'resources_missing')


def test_toml_missing_backport_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    path = importlib.util.find_spec('di_effect_compat.packaging.toml').origin
    _block_imports(monkeypatch, blocked={'tomllib', 'tomli'})
    with pytest.raises(ImportError, match='tomli is required'):
        _load_module(path, 'toml_missing')


def test_zoneinfo_missing_backport_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    path = importlib.util.find_spec('di_effect_compat.stdlib.zoneinfo').origin
    _block_imports(monkeypatch, blocked={'zoneinfo', 'backports.zoneinfo'})
    with pytest.raises(ImportError, match='backports.zoneinfo is required'):
        _load_module(path, 'zoneinfo_missing')
