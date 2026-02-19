"""Tests for importlib.metadata compatibility helpers."""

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
