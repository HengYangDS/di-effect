"""Tests for di_effect_orchestration.optional."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_orchestration.optional as optional_module

# ============================================================================
# Tests
# ============================================================================


def test_optional_overrides():
    assert optional_module.airflow_available(True) is True
    assert optional_module.airflow_available(False) is False
    assert optional_module.dagster_available(True) is True
    assert optional_module.dagster_available(False) is False
    assert optional_module.prefect_available(True) is True
    assert optional_module.prefect_available(False) is False
    assert optional_module.dolphinscheduler_available(True) is True
    assert optional_module.dolphinscheduler_available(False) is False
