"""Tests for dispatch foundation helpers."""

# ============================================================================
# Imports
# ============================================================================

import functools

import di_effect_foundation.runtime.dispatch as dispatch_module

# ============================================================================
# Tests
# ============================================================================


def test_dispatch_exports_stdlib_primitive() -> None:
    assert dispatch_module.singledispatchmethod is functools.singledispatchmethod
