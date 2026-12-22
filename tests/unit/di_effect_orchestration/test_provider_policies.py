"""Tests for compiled orchestration provider-policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_orchestration.runtime.providers.policies import compile_provider_policies
from di_effect_orchestration.runtime.providers.policies import provider_policy
from di_effect_orchestration.runtime.providers.registry import PROVIDER_AIRFLOW
from di_effect_orchestration.runtime.providers.registry import PROVIDER_DAGSTER
from di_effect_orchestration.runtime.providers.registry import PROVIDER_DOLPHINSCHEDULER
from di_effect_orchestration.runtime.providers.registry import PROVIDER_PREFECT

# ============================================================================
# Tests
# ============================================================================


def test_compile_provider_policies_projects_supported_provider_facets() -> None:
    policies = compile_provider_policies(
        {
            "resource.queue": "etl",
            "resource.concurrency": 4,
            "resource.cpu": 2.0,
            "resource.memory_mb": 512,
            "resource.service_account": "daily-batch",
            "resource.priority": "high",
            "sla.max_duration_s": 120,
            "release.version": "2026.1",
            "partition.key": "orders",
            "partition.granularity": "day",
        }
    )

    assert policies[PROVIDER_AIRFLOW] == {
        "pool": "etl",
        "pool_slots": 4,
        "sla_s": 120,
        "cpu": 2.0,
        "memory_mb": 512,
    }
    assert policies[PROVIDER_DAGSTER] == {
        "run_tags": {
            "resource.queue": "etl",
            "release.version": "2026.1",
            "resource.cpu": 2.0,
            "resource.memory_mb": 512,
            "resource.service_account": "daily-batch",
            "resource.priority": "high",
            "partition": "orders:day",
        },
        "max_concurrency": 4,
        "sla_s": 120,
    }
    assert policies[PROVIDER_PREFECT] == {
        "work_pool": "etl",
        "concurrency_limit": 4,
        "timeout_s": 120,
    }
    assert policies[PROVIDER_DOLPHINSCHEDULER] == {
        "worker_group": "etl",
        "max_running": 4,
        "timeout_s": 120,
    }


def test_compile_provider_policies_omits_empty_provider_entries() -> None:
    policies = compile_provider_policies({})
    assert policies == {}


def test_provider_policy_returns_copy_and_unknown_provider_defaults_to_empty() -> None:
    policies = compile_provider_policies({"resource.queue": "etl"})

    airflow_policy = provider_policy(policies, PROVIDER_AIRFLOW)
    airflow_policy["pool"] = "mutated"

    assert provider_policy(policies, PROVIDER_AIRFLOW)["pool"] == "etl"
    assert provider_policy(policies, "unknown-provider") == {}


def test_provider_policy_rejects_blank_provider_name() -> None:
    with pytest.raises(ValueError, match="provider"):
        provider_policy({}, "  ")
