"""Tests for ``di_effect_foundation.runtime.map_backend``."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_foundation.runtime.map_backend as map_backend_module

# ============================================================================
# Private Helpers
# ============================================================================


def _reload_map_backend() -> object:
    return importlib.reload(map_backend_module)


# ============================================================================
# Tests
# ============================================================================


def test_map_backend_handles_none_and_empty() -> None:
    module = _reload_map_backend()
    assert module.map_backend(None).to_dict() == {}
    assert module.map_backend({}).to_dict() == {}


def test_map_backend_converts_mapping() -> None:
    module = _reload_map_backend()
    data = {'a': 1, 'b': 2}
    result = module.map_backend(data)
    assert result.to_dict() == data
    assert result.get('a') == 1
