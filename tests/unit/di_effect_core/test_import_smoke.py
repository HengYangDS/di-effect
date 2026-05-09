"""Import smoke tests for core modules."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import importlib.util
import runpy
import sys

import pytest

# ============================================================================
# Test Data
# ============================================================================

MODULES = [
    'di_effect_core.computation.io',
    'di_effect_core.computation.reader',
    'di_effect_core.computation.state',
    'di_effect_core.computation.writer',
    'di_effect_core.concurrency.asyncio',
    'di_effect_core.config.env',
    'di_effect_core.diagnostics.core',
    'di_effect_core.exceptions.configuration.config',
    'di_effect_core.exceptions.configuration.violation',
    'di_effect_core.exceptions.resolution.optional',
    'di_effect_core.keys.core',
    'di_effect_core.keys',
    'di_effect_core.normalize',
    'di_effect_core.optional.core',
    'di_effect_core.optional.docs',
    'di_effect_core.optional',
    'di_effect_core.policy.strategies',
    'di_effect_core.policy',
    'di_effect_core.result.base',
    'di_effect_core.result',
    'di_effect_core.runtime.cache',
    'di_effect_core.runtime',
    'di_effect_core.runtime.resilience',
    'di_effect_core.scope.asyncio',
    'di_effect_core.serde',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _run_module(module_name: str) -> object:
    had_existing = module_name in sys.modules
    existing = sys.modules.get(module_name)
    if had_existing:
        sys.modules.pop(module_name, None)
    try:
        spec = importlib.util.find_spec(module_name)
        if spec is None:
            message = f'Module not found: {module_name}'
            raise ImportError(message)
        if spec.submodule_search_locations is not None:
            return importlib.import_module(module_name)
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
def test_core_module_runpy_smoke(module_name: str) -> None:
    result = _run_module(module_name)
    if isinstance(result, dict):
        assert result.get('__name__') == '__main__'
    else:
        assert result.__name__ == module_name
