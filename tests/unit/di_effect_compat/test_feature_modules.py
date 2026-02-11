"""Tests for feature-oriented compat modules."""

import builtins
import contextlib
import functools
import importlib
import sys
import types


def _stub_module(name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    return module


def _reload_module(name):
    sys.modules.pop(name, None)
    return importlib.import_module(name)


def test_metadata_fallbacks_when_entry_points_missing_params(monkeypatch):
    import importlib as importlib_pkg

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

    monkeypatch.setitem(sys.modules, 'importlib.metadata', stdlib_metadata)
    monkeypatch.setattr(importlib_pkg, 'metadata', stdlib_metadata, raising=False)
    monkeypatch.setitem(sys.modules, 'importlib_metadata', backport_metadata)

    module = _reload_module('di_effect_compat.metadata')
    assert module.metadata is backport_metadata
    assert module.entry_points is backport_metadata.entry_points

    monkeypatch.undo()
    _reload_module('di_effect_compat.metadata')


def test_metadata_prefers_stdlib_when_signature_supported(monkeypatch):
    import importlib as importlib_pkg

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

    monkeypatch.setitem(sys.modules, 'importlib.metadata', stdlib_metadata)
    monkeypatch.setattr(importlib_pkg, 'metadata', stdlib_metadata, raising=False)
    monkeypatch.setitem(sys.modules, 'importlib_metadata', backport_metadata)

    module = _reload_module('di_effect_compat.metadata')
    assert module.metadata is stdlib_metadata
    assert module.entry_points is _entry_points_with_group

    monkeypatch.undo()
    _reload_module('di_effect_compat.metadata')


def test_resources_fallbacks_when_files_missing(monkeypatch):
    import importlib as importlib_pkg

    stdlib_resources = _stub_module('importlib.resources')
    backport_resources = _stub_module('importlib_resources', files=lambda *args, **kwargs: 'files')

    monkeypatch.setitem(sys.modules, 'importlib.resources', stdlib_resources)
    monkeypatch.setattr(importlib_pkg, 'resources', stdlib_resources, raising=False)
    monkeypatch.setitem(sys.modules, 'importlib_resources', backport_resources)

    module = _reload_module('di_effect_compat.resources')
    assert module.resources is backport_resources
    assert module.files is backport_resources.files

    monkeypatch.undo()
    _reload_module('di_effect_compat.resources')


def test_zoneinfo_fallbacks_when_stdlib_missing(monkeypatch):
    stdlib_zoneinfo = _stub_module('zoneinfo')
    backport_zoneinfo = _stub_module(
        'backports.zoneinfo',
        ZoneInfo=type('ZoneInfo', (), {}),
        available_timezones=lambda: {'UTC'},
    )

    monkeypatch.setitem(sys.modules, 'zoneinfo', stdlib_zoneinfo)
    monkeypatch.setitem(sys.modules, 'backports.zoneinfo', backport_zoneinfo)

    module = _reload_module('di_effect_compat.zoneinfo')
    assert module.ZoneInfo is backport_zoneinfo.ZoneInfo
    assert module.available_timezones is backport_zoneinfo.available_timezones

    monkeypatch.undo()
    _reload_module('di_effect_compat.zoneinfo')


def test_contextlib_fallbacks_when_missing(monkeypatch):
    async_gen_mod = _stub_module('async_generator', asynccontextmanager=lambda fn: fn)
    monkeypatch.setitem(sys.modules, 'async_generator', async_gen_mod)
    monkeypatch.delattr(contextlib, 'asynccontextmanager', raising=False)
    monkeypatch.delattr(contextlib, 'nullcontext', raising=False)

    module = _reload_module('di_effect_compat.contextlib')
    assert module.asynccontextmanager is async_gen_mod.asynccontextmanager

    with module.nullcontext(123) as value:
        assert value == 123

    monkeypatch.undo()
    _reload_module('di_effect_compat.contextlib')


def test_dispatch_fallbacks_when_missing(monkeypatch):
    dispatch_mod = _stub_module('singledispatchmethod', singledispatchmethod=lambda fn: fn)
    monkeypatch.setitem(sys.modules, 'singledispatchmethod', dispatch_mod)
    monkeypatch.delattr(functools, 'singledispatchmethod', raising=False)

    module = _reload_module('di_effect_compat.dispatch')
    assert module.singledispatchmethod is dispatch_mod.singledispatchmethod

    monkeypatch.undo()
    _reload_module('di_effect_compat.dispatch')


def test_tomllib_fallbacks_when_missing(monkeypatch):
    tomli_stub = _stub_module('tomli')
    monkeypatch.setitem(sys.modules, 'tomli', tomli_stub)

    original_import = builtins.__import__

    def _import(name, *args, **kwargs):
        if name == 'tomllib':
            raise ImportError('missing tomllib')
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', _import)

    module = _reload_module('di_effect_compat.toml')
    assert module.tomllib is tomli_stub

    monkeypatch.undo()
    _reload_module('di_effect_compat.toml')
