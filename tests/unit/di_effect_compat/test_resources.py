"""Tests for importlib.resources compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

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


def test_resources_fallbacks_when_files_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    stdlib_resources = _stub_module('importlib.resources')
    backport_resources = _stub_module('importlib_resources', files=lambda *args, **kwargs: 'files')

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'importlib.resources', stdlib_resources)
        patch.setattr(importlib, 'resources', stdlib_resources, raising=False)
        patch.setitem(sys.modules, 'importlib_resources', backport_resources)

        module = reload_module('di_effect_compat.packaging.resources')
        assert module.resources is backport_resources
        assert module.files is backport_resources.files

    reload_module('di_effect_compat.packaging.resources')


def test_resources_prefers_stdlib_when_files_available(monkeypatch: pytest.MonkeyPatch) -> None:
    stdlib_resources = _stub_module('importlib.resources', files=lambda *args, **kwargs: 'files')
    backport_resources = _stub_module(
        'importlib_resources', files=lambda *args, **kwargs: 'backport'
    )

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'importlib.resources', stdlib_resources)
        patch.setattr(importlib, 'resources', stdlib_resources, raising=False)
        patch.setitem(sys.modules, 'importlib_resources', backport_resources)

        module = reload_module('di_effect_compat.packaging.resources')
        assert module.resources is stdlib_resources
        assert module.files is stdlib_resources.files

    reload_module('di_effect_compat.packaging.resources')
