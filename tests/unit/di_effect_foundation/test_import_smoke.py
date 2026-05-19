"""Import smoke tests for python portability modules."""

# ============================================================================
# Imports
# ============================================================================

import runpy
import sys

import pytest

# ============================================================================
# Test Data
# ============================================================================

MODULES = [
    'di_effect_foundation.runtime.attrs',
    'di_effect_foundation.runtime.map_backend',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _run_module(module_name: str) -> dict:
    had_existing = module_name in sys.modules
    existing = sys.modules.get(module_name)
    sys.modules.pop(module_name, None)
    try:
        return runpy.run_module(module_name, run_name='__main__')
    finally:
        if had_existing:
            sys.modules[module_name] = existing
        else:
            sys.modules.pop(module_name, None)


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('module_name', MODULES)
def test_foundation_module_runpy_smoke(module_name: str) -> None:
    result = _run_module(module_name)
    assert result.get('__name__') == '__main__'
