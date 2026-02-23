"""Import smoke tests for core modules."""

# ============================================================================
# Imports
# ============================================================================

import runpy
import sys

import pytest

# ============================================================================
# Tests
# ============================================================================

MODULES = [
    'di_effect_core.config.env',
    'di_effect_core.keys.core',
    'di_effect_core.optional.core',
    'di_effect_core.policy.strategies',
    'di_effect_core.result.base',
]


def _run_module(module_name: str) -> dict:
    sys.modules.pop(module_name, None)
    return runpy.run_module(module_name, run_name='__main__')


@pytest.mark.parametrize('module_name', MODULES)
def test_core_module_runpy_smoke(module_name: str) -> None:
    result = _run_module(module_name)
    assert result.get('__name__') == '__main__'
