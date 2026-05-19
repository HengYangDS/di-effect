"""Tests for importlib.resources foundation helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.resources as resources

import di_effect_foundation.packaging.resources as resources_module

# ============================================================================
# Tests
# ============================================================================


def test_resources_exports_stdlib_resource_surface() -> None:
    assert resources_module.resources is resources
    assert resources_module.files is resources.files
