"""Import smoke tests for surface modules."""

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
    'di_effect_surface.context.invocation',
    'di_effect_surface.transport.grpc',
    'di_effect_surface.transport.mcp',
    'di_effect_surface.transport.web',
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
def test_surface_module_runpy_smoke(module_name: str) -> None:
    result = _run_module(module_name)
    assert result.get('__name__') == '__main__'
