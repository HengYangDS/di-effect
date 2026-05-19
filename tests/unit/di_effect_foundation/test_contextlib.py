"""Tests for contextlib foundation helpers."""

# ============================================================================
# Imports
# ============================================================================

import contextlib

import di_effect_foundation.stdlib.contextlib as contextlib_module

# ============================================================================
# Tests
# ============================================================================


def test_contextlib_exports_stdlib_primitives() -> None:
    assert contextlib_module.asynccontextmanager is contextlib.asynccontextmanager
    assert contextlib_module.nullcontext is contextlib.nullcontext


def test_nullcontext_enters_value() -> None:
    with contextlib_module.nullcontext(42) as value:
        assert value == 42
