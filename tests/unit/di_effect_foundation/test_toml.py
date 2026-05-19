"""Tests for tomllib foundation helpers."""

# ============================================================================
# Imports
# ============================================================================

import tomllib

import di_effect_foundation.packaging.toml as toml_module

# ============================================================================
# Tests
# ============================================================================


def test_toml_exports_stdlib_tomllib() -> None:
    assert toml_module.tomllib is tomllib
