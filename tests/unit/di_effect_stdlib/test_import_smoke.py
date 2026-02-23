"""Import smoke tests for stdlib modules."""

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
    'di_effect_stdlib.casting.converters',
    'di_effect_stdlib.casting.core',
    'di_effect_stdlib.casting.strategies',
    'di_effect_stdlib.config.env',
]


def _run_module(module_name: str) -> dict:
    sys.modules.pop(module_name, None)
    return runpy.run_module(module_name, run_name='__main__')


@pytest.mark.parametrize('module_name', MODULES)
def test_stdlib_module_runpy_smoke(module_name: str) -> None:
    result = _run_module(module_name)
    assert result.get('__name__') == '__main__'
