"""Shared fixtures for di_effect_core unit tests."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.injector.global_cache import clear_global_cache

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _reset_global_cache() -> None:
    clear_global_cache()
    yield
    clear_global_cache()
