"""Coverage reload tests for python portability modules."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import importlib
import sys

import pytest

from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _block_imports(monkeypatch: pytest.MonkeyPatch, blocked: object) -> None:
    original_import = builtins.__import__
    original_import_module = importlib.import_module

    def _import(
        name: object,
        globals: object = None,
        locals: object = None,
        fromlist: object = (),
        level: object = 0,
    ) -> object:
        if name in blocked:
            message = f'missing {name}'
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


def test_compat_init_reload() -> None:
    import di_effect_compat as compat_pkg

    compat_pkg = importlib.reload(compat_pkg)
    assert '__all__' not in vars(compat_pkg)


def test_metadata_backport_missing_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    import importlib.metadata as std_metadata

    import di_effect_compat.packaging.distribution as metadata_mod

    def entry_points() -> object:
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


def test_zoneinfo_backport_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    import di_effect_compat.stdlib.zoneinfo as zoneinfo_mod

    dummy = TestNamespace(ZoneInfo=object(), available_timezones=lambda: {'UTC'})
    monkeypatch.setitem(sys.modules, 'backports.zoneinfo', dummy)
    _block_imports(monkeypatch, {'zoneinfo'})

    reloaded = importlib.reload(zoneinfo_mod)
    assert reloaded.ZoneInfo is dummy.ZoneInfo
    assert 'UTC' in reloaded.available_timezones()

    monkeypatch.undo()
    sys.modules.pop('backports.zoneinfo', None)
    importlib.reload(zoneinfo_mod)
