"""Import smoke tests for stdlib modules."""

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
    'di_effect_stdlib.casting.converters',
    'di_effect_stdlib.casting.core',
    'di_effect_stdlib.casting.strategies',
    'di_effect_stdlib.interop.collections',
    'di_effect_stdlib.config.env',
    'di_effect_stdlib.runtime.context',
    'di_effect_stdlib.interop.headers',
    'di_effect_stdlib.runtime.parallel',
    'di_effect_stdlib.interop.serialization',
    'di_effect_stdlib.runtime.system',
    'di_effect_stdlib.text',
    'di_effect_stdlib.interop.validation',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _run_module(module_name: str) -> dict:
    sys.modules.pop(module_name, None)
    return runpy.run_module(module_name, run_name='__main__')


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('module_name', MODULES)
def test_stdlib_module_runpy_smoke(module_name: str) -> None:
    result = _run_module(module_name)
    assert result.get('__name__') == '__main__'
