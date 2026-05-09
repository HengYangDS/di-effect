"""Help-smoke coverage for env entrypoints."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.host_env.__main__ as host_env_main
import di_effect_tooling.repo.requirements.__main__ as requirements_main
from tests.unit.di_effect_tooling.support.entrypoints import assert_help_module

# ============================================================================
# Test Data
# ============================================================================

ENV_ENTRYPOINTS = (
    (
        host_env_main,
        'di_effect_tooling.repo.host_env',
    ),
    (
        requirements_main,
        'di_effect_tooling.repo.requirements',
    ),
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'module_name'), ENV_ENTRYPOINTS)
def test_env_module_entrypoints_load_with_help(module: object, module_name: str) -> None:
    assert module.__file__ is not None
    assert_help_module(module_name)
