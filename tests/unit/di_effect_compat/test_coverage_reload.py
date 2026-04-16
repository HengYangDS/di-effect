"""Coverage reload tests for compat modules."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import importlib
import sys
import types

import pytest

# ============================================================================
# Helpers
# ============================================================================


def _block_imports(monkeypatch, blocked):
    original_import = builtins.__import__
    original_import_module = importlib.import_module

    def _import(name, globals=None, locals=None, fromlist=(), level=0):
        if name in blocked:
            message = 'missing {}'.format(name)
            raise ImportError(message)
        return original_import(name, globals, locals, fromlist, level)

    def _import_module(name, package=None):
        if name in blocked:
            message = 'missing {}'.format(name)
            raise ImportError(message)
        return original_import_module(name, package)

    monkeypatch.setattr(builtins, '__import__', _import)
    monkeypatch.setattr(importlib, 'import_module', _import_module)


# ============================================================================
# Tests
# ============================================================================


def test_compat_init_reload():
    import di_effect_compat as compat_pkg

    compat_pkg = importlib.reload(compat_pkg)
    assert compat_pkg.__all__ == []


def test_metadata_backport_missing_raises(monkeypatch):
    import di_effect_compat.metadata as metadata_mod

    std_metadata = types.ModuleType('importlib.metadata')

    def entry_points():
        return ()

    std_metadata.PackageNotFoundError = type('PackageNotFoundError', (Exception,), {})
    std_metadata.entry_points = entry_points
    monkeypatch.setitem(sys.modules, 'importlib.metadata', std_metadata)
    monkeypatch.setattr(importlib, 'metadata', std_metadata, raising=False)
    _block_imports(monkeypatch, {'importlib_metadata'})

    with pytest.raises(ImportError, match='importlib-metadata is required'):
        importlib.reload(metadata_mod)

    monkeypatch.undo()
    importlib.reload(metadata_mod)


def test_zoneinfo_backport_fallback(monkeypatch):
    import di_effect_compat.zoneinfo as zoneinfo_mod

    dummy = types.SimpleNamespace(ZoneInfo=object(), available_timezones=lambda: {'UTC'})
    monkeypatch.setitem(sys.modules, 'backports.zoneinfo', dummy)
    _block_imports(monkeypatch, {'zoneinfo'})

    reloaded = importlib.reload(zoneinfo_mod)
    assert reloaded.ZoneInfo is dummy.ZoneInfo
    assert 'UTC' in reloaded.available_timezones()

    monkeypatch.undo()
    sys.modules.pop('backports.zoneinfo', None)
    importlib.reload(zoneinfo_mod)
