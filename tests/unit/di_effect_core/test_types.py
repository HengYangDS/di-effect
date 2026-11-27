"""Tests for core type helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_core.types as types

# ============================================================================
# Tests
# ============================================================================


def test_types_module_reload_and_type_variables() -> None:
    module = importlib.reload(types)
    assert not hasattr(module, "__all__")
    assert module.T.__name__ == "T"
    assert module.E.__bound__ is None
    assert module.K.__name__ == "K"
    assert module.E_contra.__contravariant__ is True
    assert module.T_contra.__contravariant__ is True
