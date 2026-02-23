"""Import smoke tests for compat modules."""

# ============================================================================
# Imports
# ============================================================================

import runpy

import pytest

# ============================================================================
# Tests
# ============================================================================

MODULES = [
    'di_effect_compat.attrs',
    'di_effect_compat.map_backend',
]


@pytest.mark.parametrize('module_name', MODULES)
def test_compat_module_runpy_smoke(module_name: str) -> None:
    result = runpy.run_module(module_name, run_name='__main__')
    assert result.get('__name__') == '__main__'
