"""Tests for importlib.resources compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
import types

# ============================================================================
# Helpers
# ============================================================================


def _stub_module(name, **attrs):
    """Internal helper for stub module."""
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    return module


def _reload_module(name):
    """Internal helper for reload module."""
    sys.modules.pop(name, None)
    return importlib.import_module(name)


# ============================================================================
# Tests
# ============================================================================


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


def test_resources_prefers_stdlib_when_files_available(monkeypatch):
    stdlib_resources = _stub_module('importlib.resources', files=lambda *args, **kwargs: 'files')
    backport_resources = _stub_module(
        'importlib_resources', files=lambda *args, **kwargs: 'backport'
    )

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'importlib.resources', stdlib_resources)
        patch.setattr(importlib, 'resources', stdlib_resources, raising=False)
        patch.setitem(sys.modules, 'importlib_resources', backport_resources)

        module = _reload_module('di_effect_compat.resources')
        assert module.resources is stdlib_resources
        assert module.files is stdlib_resources.files

    _reload_module('di_effect_compat.resources')
