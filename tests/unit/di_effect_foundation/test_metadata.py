"""Tests for importlib.metadata foundation helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.metadata as metadata

import di_effect_foundation.packaging.distribution as distribution_module

# ============================================================================
# Tests
# ============================================================================


def test_metadata_exports_stdlib_distribution_surface() -> None:
    assert distribution_module.metadata is metadata
    assert distribution_module.entry_points is metadata.entry_points
    assert distribution_module.PackageNotFoundError is metadata.PackageNotFoundError
