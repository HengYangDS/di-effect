"""Tests for the Kubernetes partition Pod shell."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_orchestration.platforms.kubernetes import ENGINE_MEMORY_ENV
from di_effect_orchestration.platforms.kubernetes import KUEUE_QUEUE_LABEL
from di_effect_orchestration.platforms.kubernetes import QUEUE_LABEL
from di_effect_orchestration.platforms.kubernetes import build_pod_manifest
from di_effect_orchestration.platforms.kubernetes import cpu_quantity
from di_effect_orchestration.platforms.kubernetes import memory_quantity
from di_effect_orchestration.runtime.ir import Resource

# ============================================================================
# Tests
# ============================================================================


def test_a_partition_pod_carries_requests_limits_and_a_service_account() -> None:
    resource = Resource(
        cpu=1.5,
        memory_mb=2048,
        queue="backfill",
        priority="high",
        service_account="backfill-batch",
    )
    pod = build_pod_manifest(
        resource,
        name="export-bars-2026-01-02",
        image="example/lake-engine:1",
        engine_memory_mb=1536,
        command=("python", "-m", "export_bars"),
        env={"DI_EFFECT_PARTITION": "2026-01-02"},
    )
    assert pod["apiVersion"] == "v1"
    assert pod["kind"] == "Pod"
    assert pod["metadata"] == {
        "name": "export-bars-2026-01-02",
        "labels": {QUEUE_LABEL: "backfill", KUEUE_QUEUE_LABEL: "backfill"},
    }
    spec = pod["spec"]
    assert spec["serviceAccountName"] == "backfill-batch"
    assert spec["priorityClassName"] == "high"
    assert spec["restartPolicy"] == "Never"
    container = spec["containers"][0]
    assert container["name"] == "engine"
    assert container["image"] == "example/lake-engine:1"
    assert container["resources"] == {
        "requests": {"cpu": "1500m", "memory": "2048Mi"},
        "limits": {"cpu": "1500m", "memory": "2048Mi"},
    }
    assert container["command"] == ["python", "-m", "export_bars"]
    assert container["env"] == [
        {"name": ENGINE_MEMORY_ENV, "value": "1536"},
        {"name": "DI_EFFECT_PARTITION", "value": "2026-01-02"},
    ]


def test_a_pod_refuses_a_missing_service_account_or_an_oversized_engine_limit() -> None:
    anonymous = Resource(cpu=1.0, memory_mb=1024)
    with pytest.raises(ValueError, match="service account"):
        build_pod_manifest(anonymous, name="p", image="img:1")
    named = Resource(cpu=1.0, memory_mb=1024, service_account="daily-batch")
    with pytest.raises(ValueError, match="engine memory limit"):
        build_pod_manifest(named, name="p", image="img:1", engine_memory_mb=1025)
    at_limit = build_pod_manifest(named, name="p", image="img:1", engine_memory_mb=1024)
    assert at_limit["spec"]["containers"][0]["resources"]["limits"]["memory"] == "1024Mi"
    assert at_limit["spec"]["containers"][0]["env"] == [
        {"name": ENGINE_MEMORY_ENV, "value": "1024"}
    ]
    assert "priorityClassName" not in at_limit["spec"]
    default_limit = build_pod_manifest(named, name="p", image="img:1")
    assert default_limit["spec"]["containers"][0]["env"] == [
        {"name": ENGINE_MEMORY_ENV, "value": "1024"}
    ]
    with pytest.raises(ValueError):
        build_pod_manifest(named, name="Bad_Name", image="img:1")
    with pytest.raises(ValueError):
        build_pod_manifest(named, name=" ", image="img:1")
    with pytest.raises(ValueError):
        build_pod_manifest(named, name="p", image="")
    for bad in (0, -1, True):
        with pytest.raises((ValueError, TypeError)):
            build_pod_manifest(named, name="p", image="img:1", engine_memory_mb=bad)
    with pytest.raises(ValueError, match=ENGINE_MEMORY_ENV):
        build_pod_manifest(named, name="p", image="img:1", env={ENGINE_MEMORY_ENV: "12"})


def test_kubernetes_quantities() -> None:
    assert cpu_quantity(2.0) == "2"
    assert cpu_quantity(0.5) == "500m"
    assert cpu_quantity(1.25) == "1250m"
    assert cpu_quantity(0.0005) == "1m"
    assert cpu_quantity(0.0004) == "1m"
    assert memory_quantity(512) == "512Mi"
