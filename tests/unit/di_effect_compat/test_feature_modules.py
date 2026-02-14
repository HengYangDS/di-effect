"""Tests for feature-oriented compat modules."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import contextlib
import functools
import importlib
import sys
import types

# ============================================================================
# Helpers
# ============================================================================


def _stub_module(name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    return module


def _reload_module(name):
    sys.modules.pop(name, None)
    return importlib.import_module(name)


# ============================================================================
# Tests
# ============================================================================


def test_metadata_fallbacks_when_entry_points_missing_params(monkeypatch):
    def _entry_points_no_args():
        return {}

    stdlib_metadata = _stub_module(
        'importlib.metadata',
        PackageNotFoundError=type('PackageNotFoundError', (Exception,), {}),
        entry_points=_entry_points_no_args,
    )
    backport_metadata = _stub_module(
        'importlib_metadata',
        PackageNotFoundError=type('PackageNotFoundError', (Exception,), {}),
        entry_points=lambda *args, **kwargs: {'ok': True},
    )

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'importlib.metadata', stdlib_metadata)
        patch.setattr(importlib, 'metadata', stdlib_metadata, raising=False)
        patch.setitem(sys.modules, 'importlib_metadata', backport_metadata)

        module = _reload_module('di_effect_compat.metadata')
        assert module.metadata is backport_metadata
        assert module.entry_points is backport_metadata.entry_points

    _reload_module('di_effect_compat.metadata')


def test_metadata_prefers_stdlib_when_signature_supported(monkeypatch):
    def _entry_points_with_group(group=None):
        return {}

    stdlib_metadata = _stub_module(
        'importlib.metadata',
        PackageNotFoundError=type('PackageNotFoundError', (Exception,), {}),
        entry_points=_entry_points_with_group,
    )
    backport_metadata = _stub_module(
        'importlib_metadata',
        PackageNotFoundError=type('PackageNotFoundError', (Exception,), {}),
        entry_points=lambda *args, **kwargs: {},
    )

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'importlib.metadata', stdlib_metadata)
        patch.setattr(importlib, 'metadata', stdlib_metadata, raising=False)
        patch.setitem(sys.modules, 'importlib_metadata', backport_metadata)

        module = _reload_module('di_effect_compat.metadata')
        assert module.metadata is stdlib_metadata
        assert module.entry_points is _entry_points_with_group

    _reload_module('di_effect_compat.metadata')


def test_resources_fallbacks_when_files_missing(monkeypatch):
    stdlib_resources = _stub_module('importlib.resources')
    backport_resources = _stub_module('importlib_resources', files=lambda *args, **kwargs: 'files')
    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'importlib.resources', stdlib_resources)
        patch.setattr(importlib, 'resources', stdlib_resources, raising=False)
        patch.setitem(sys.modules, 'importlib_resources', backport_resources)

        module = _reload_module('di_effect_compat.resources')
        assert module.resources is backport_resources
        assert module.files is backport_resources.files

    _reload_module('di_effect_compat.resources')


def test_zoneinfo_fallbacks_when_stdlib_missing(monkeypatch):
    stdlib_zoneinfo = _stub_module('zoneinfo')
    backport_zoneinfo = _stub_module(
        'backports.zoneinfo',
        ZoneInfo=type('ZoneInfo', (), {}),
        available_timezones=lambda: {'UTC'},
    )

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'zoneinfo', stdlib_zoneinfo)
        patch.setitem(sys.modules, 'backports.zoneinfo', backport_zoneinfo)

        module = _reload_module('di_effect_compat.zoneinfo')
        assert module.ZoneInfo is backport_zoneinfo.ZoneInfo
        assert module.available_timezones is backport_zoneinfo.available_timezones

    _reload_module('di_effect_compat.zoneinfo')


def test_contextlib_fallbacks_when_missing(monkeypatch):
    async_gen_mod = _stub_module('async_generator', asynccontextmanager=lambda fn: fn)
    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'async_generator', async_gen_mod)
        patch.delattr(contextlib, 'asynccontextmanager', raising=False)
        patch.delattr(contextlib, 'nullcontext', raising=False)

        module = _reload_module('di_effect_compat.contextlib')
        assert module.asynccontextmanager is async_gen_mod.asynccontextmanager

        with module.nullcontext(123) as value:
            assert value == 123

    _reload_module('di_effect_compat.contextlib')


def test_dispatch_fallbacks_when_missing(monkeypatch):
    dispatch_mod = _stub_module('singledispatchmethod', singledispatchmethod=lambda fn: fn)
    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'singledispatchmethod', dispatch_mod)
        patch.delattr(functools, 'singledispatchmethod', raising=False)

        module = _reload_module('di_effect_compat.dispatch')
        assert module.singledispatchmethod is dispatch_mod.singledispatchmethod

    _reload_module('di_effect_compat.dispatch')


def test_tomllib_fallbacks_when_missing(monkeypatch):
    tomli_stub = _stub_module('tomli')
    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'tomli', tomli_stub)
        original_import = builtins.__import__

        def _import(name, *args, **kwargs):
            if name == 'tomllib':
                raise ImportError('missing tomllib')
            return original_import(name, *args, **kwargs)

        patch.setattr(builtins, '__import__', _import)

        module = _reload_module('di_effect_compat.toml')
        assert module.tomllib is tomli_stub

    _reload_module('di_effect_compat.toml')
