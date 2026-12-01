"""Import smoke tests for adapter modules."""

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
    "di_effect_adapters.messaging.kafka",
    "di_effect_adapters.messaging.postgres",
    "di_effect_adapters.messaging.rabbitmq",
    "di_effect_adapters.network.http",
    "di_effect_adapters.storage.filesystem",
    "di_effect_adapters.storage.ftp",
    "di_effect_adapters.storage.object_store",
    "di_effect_adapters.storage.sftp",
    "di_effect_adapters.database.resource_pool",
    "di_effect_adapters.cache.redis",
    "di_effect_adapters.database.sql.execution.dispatch",
    "di_effect_adapters.database.sql.builders.statements",
]

# ============================================================================
# Private Helpers
# ============================================================================


def _run_module(module_name: str) -> dict:
    sys.modules.pop(module_name, None)
    return runpy.run_module(module_name, run_name="__main__")


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize("module_name", MODULES)
def test_adapters_module_runpy_smoke(module_name: str) -> None:
    result = _run_module(module_name)
    assert result.get("__name__") == "__main__"
