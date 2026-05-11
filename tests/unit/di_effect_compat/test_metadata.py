"""Tests for importlib.metadata compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import importlib
import sys

import pytest

from tests._factories import reload_module
from tests._namespace import module_double

# ============================================================================
# Private Helpers
# ============================================================================


def _stub_module(name: object, **attrs: object) -> object:
    """Return stub module."""
    module = module_double(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    return module


# ============================================================================
# Tests
# ============================================================================


def test_metadata_fallbacks_when_entry_points_missing_params(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _entry_points_no_args() -> object:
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

        module = reload_module('di_effect_compat.packaging.distribution')
        assert module.metadata is backport_metadata
        assert module.entry_points is backport_metadata.entry_points

    reload_module('di_effect_compat.packaging.distribution')


def test_metadata_prefers_stdlib_when_signature_supported(monkeypatch: pytest.MonkeyPatch) -> None:
    def _entry_points_with_group(group: object = None) -> object:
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

        module = reload_module('di_effect_compat.packaging.distribution')
        assert module.metadata is stdlib_metadata
        assert module.entry_points is _entry_points_with_group

    reload_module('di_effect_compat.packaging.distribution')


def test_metadata_raises_when_backport_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    def _entry_points_no_args() -> object:
        return {}

    stdlib_metadata = _stub_module(
        'importlib.metadata',
        PackageNotFoundError=type('PackageNotFoundError', (Exception,), {}),
        entry_points=_entry_points_no_args,
    )
    original_import = builtins.__import__

    def _import(name: object, *args: object, **kwargs: object) -> object:
        if name == 'importlib_metadata':
            raise ImportError('missing backport')
        return original_import(name, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'importlib.metadata', stdlib_metadata)
        patch.setattr(importlib, 'metadata', stdlib_metadata, raising=False)
        patch.setattr(builtins, '__import__', _import)
        patch.setitem(sys.modules, 'importlib_metadata', None)

        with pytest.raises(ImportError, match='importlib-metadata is required'):
            reload_module('di_effect_compat.packaging.distribution')

    reload_module('di_effect_compat.packaging.distribution')
