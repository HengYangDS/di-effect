"""Tests for canonical compiled orchestration runtime models."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_orchestration.runtime.compilation import compile_orchestration_plan
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.compiled.artifacts import CompiledAssetBinding
from di_effect_orchestration.runtime.compiled.artifacts import CompiledOrchestrationTrigger
from di_effect_orchestration.runtime.compiled.plan import CompiledOrchestrationPlan
from di_effect_orchestration.runtime.compiled.plan import CompiledOrchestrationTask
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource
from di_effect_orchestration.runtime.providers.registry import PROVIDER_AIRFLOW
from di_effect_orchestration.runtime.providers.registry import PROVIDER_DAGSTER
from di_effect_orchestration.runtime.providers.registry import PROVIDER_DOLPHINSCHEDULER
from di_effect_orchestration.runtime.providers.registry import PROVIDER_PREFECT

# ============================================================================
# Private Helpers
# ============================================================================


@step(outputs=("ds://orders/raw",))
def extract_orders() -> int:
    return 1


@step(inputs=("ds://orders/raw",), outputs=("ds://orders/curated",))
def load_orders(_value: int) -> int:
    return 2


# ============================================================================
# Tests
# ============================================================================


def test_compile_orchestration_plan_returns_public_compiled_models() -> None:
    spec = (
        pipeline("orders_assets")
        .metadata(
            {
                "dataset.id": "ds://orders/curated",
                "trigger.type": "event",
                "trigger.source": "kafka",
                "trigger.event": "topic://orders",
                "release.version": "2026.1",
            }
        )
        .steps(extract_orders, load_orders)
        .build()
    )

    plan = compile_orchestration_plan(
        spec,
        None,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults=None,
        strict=True,
        profile="base",
        policy_engine=None,
    )

    assert isinstance(plan, CompiledOrchestrationPlan)
    assert isinstance(plan.trigger, CompiledOrchestrationTrigger)
    assert isinstance(plan.tasks[0], CompiledOrchestrationTask)
    assert isinstance(plan.tasks[0].asset_outputs[0], CompiledAssetBinding)
    assert plan.to_payload()["lineage"]["datasets"] == (
        "ds://orders/raw",
        "ds://orders/curated",
    )


def test_compile_orchestration_plan_materializes_provider_policy_facets() -> None:
    spec = (
        pipeline("provider_policy")
        .metadata(
            {
                "dataset.id": "ds://orders/curated",
                "release.version": "2026.1",
                "partition.key": "orders",
                "partition.granularity": "day",
            }
        )
        .steps(extract_orders, load_orders)
        .build()
    )

    plan = compile_orchestration_plan(
        spec,
        None,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults={
            "resource.queue": "batch",
            "resource.concurrency": 8,
            "sla.max_duration_s": 120,
        },
        strict=True,
        profile="base",
        policy_engine=None,
    )

    assert plan.provider_policy(PROVIDER_DAGSTER)["run_tags"] == {
        "resource.queue": "batch",
        "release.version": "2026.1",
        "partition": "orders:day",
    }
    assert plan.provider_policy(PROVIDER_PREFECT)["work_pool"] == "batch"
    assert plan.provider_policy(PROVIDER_DOLPHINSCHEDULER)["timeout_s"] == 120
    assert plan.task("extract_orders").provider_policy(PROVIDER_AIRFLOW) == {
        "pool": "batch",
        "pool_slots": 8,
        "sla_s": 120,
    }
    assert "provider_policies" not in plan.to_payload()
    assert "provider_policies" not in plan.task("extract_orders").to_payload()


def test_compile_orchestration_source_wraps_public_compiled_plan() -> None:
    spec = (
        pipeline("orders_assets")
        .metadata(
            {
                "dataset.id": "ds://orders/curated",
                "release.version": "2026.1",
            }
        )
        .steps(extract_orders, load_orders)
        .build()
    )

    source = compile_orchestration_source(
        spec,
        None,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults=None,
        strict=True,
        profile="base",
        policy_engine=None,
    )

    assert isinstance(source, CompiledOrchestrationSource)
    assert isinstance(source.plan, CompiledOrchestrationPlan)
    assert not hasattr(source, "spec")
    assert not hasattr(source, "_spec")
    assert source.to_payload()["name"] == "orders_assets"
    assert tuple(task.name for task in source.plan.ordered_tasks()) == source.plan.order
    assert source.plan.task("load_orders").name == "load_orders"
    assert source.callable_for_task("load_orders") is load_orders


def test_compiled_source_rejects_missing_task_callable_bindings() -> None:
    spec = (
        pipeline("orders_assets")
        .metadata(
            {
                "dataset.id": "ds://orders/curated",
                "release.version": "2026.1",
            }
        )
        .steps(extract_orders, load_orders)
        .build()
    )
    plan = compile_orchestration_plan(
        spec,
        None,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults=None,
        strict=True,
        profile="base",
        policy_engine=None,
    )

    with pytest.raises(ValueError, match="task callable bindings must match compiled plan tasks"):
        CompiledOrchestrationSource(
            task_callables={"extract_orders": extract_orders},
            plan=plan,
        )


def test_compiled_source_rejects_non_callable_task_bindings() -> None:
    spec = (
        pipeline("orders_assets")
        .metadata(
            {
                "dataset.id": "ds://orders/curated",
                "release.version": "2026.1",
            }
        )
        .steps(extract_orders, load_orders)
        .build()
    )
    plan = compile_orchestration_plan(
        spec,
        None,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults=None,
        strict=True,
        profile="base",
        policy_engine=None,
    )

    with pytest.raises(TypeError, match="task callable bindings must be callable"):
        CompiledOrchestrationSource(
            task_callables={
                "extract_orders": extract_orders,
                "load_orders": "not-callable",
            },
            plan=plan,
        )


def test_compiled_plan_rejects_duplicate_task_names() -> None:
    with pytest.raises(ValueError, match="compiled plan task names must be unique"):
        CompiledOrchestrationPlan(
            name="duplicate_tasks",
            tasks=(
                CompiledOrchestrationTask(name="extract", callable="demo.extract"),
                CompiledOrchestrationTask(name="extract", callable="demo.extract_alias"),
            ),
        )


def test_compiled_plan_rejects_order_that_drifts_from_tasks() -> None:
    with pytest.raises(ValueError, match="compiled plan order must match compiled task names"):
        CompiledOrchestrationPlan(
            name="bad_order",
            order=("extract", "missing"),
            tasks=(
                CompiledOrchestrationTask(name="extract", callable="demo.extract"),
                CompiledOrchestrationTask(name="load", callable="demo.load"),
            ),
        )


def test_compiled_plan_rejects_edges_that_reference_missing_tasks() -> None:
    with pytest.raises(ValueError, match="compiled plan edges must reference compiled task names"):
        CompiledOrchestrationPlan(
            name="bad_edges",
            order=("extract",),
            edges=(("extract", "load"),),
            tasks=(CompiledOrchestrationTask(name="extract", callable="demo.extract"),),
        )


def test_compiled_plan_rejects_non_topological_order() -> None:
    with pytest.raises(ValueError, match="compiled plan order must be topological"):
        CompiledOrchestrationPlan(
            name="bad_topology",
            order=("load", "extract"),
            edges=(("extract", "load"),),
            tasks=(
                CompiledOrchestrationTask(
                    name="extract",
                    callable="demo.extract",
                    downstream_tasks=("load",),
                ),
                CompiledOrchestrationTask(
                    name="load",
                    callable="demo.load",
                    upstream_tasks=("extract",),
                ),
            ),
        )


def test_compiled_plan_rejects_task_upstream_topology_drift() -> None:
    with pytest.raises(
        ValueError,
        match="compiled task upstream topology must match compiled plan edges",
    ):
        CompiledOrchestrationPlan(
            name="bad_upstream_topology",
            order=("extract", "load"),
            edges=(("extract", "load"),),
            tasks=(
                CompiledOrchestrationTask(
                    name="extract",
                    callable="demo.extract",
                    downstream_tasks=("load",),
                ),
                CompiledOrchestrationTask(
                    name="load",
                    callable="demo.load",
                    upstream_tasks=("other",),
                ),
            ),
        )


def test_compiled_plan_rejects_task_downstream_topology_drift() -> None:
    with pytest.raises(
        ValueError,
        match="compiled task downstream topology must match compiled plan edges",
    ):
        CompiledOrchestrationPlan(
            name="bad_downstream_topology",
            order=("extract", "load"),
            edges=(("extract", "load"),),
            tasks=(
                CompiledOrchestrationTask(
                    name="extract",
                    callable="demo.extract",
                    downstream_tasks=("other",),
                ),
                CompiledOrchestrationTask(
                    name="load",
                    callable="demo.load",
                    upstream_tasks=("extract",),
                ),
            ),
        )


def test_compiled_plan_rejects_roots_that_drift_from_edges() -> None:
    with pytest.raises(ValueError, match="compiled plan roots must match edge-derived roots"):
        CompiledOrchestrationPlan(
            name="bad_roots",
            order=("extract", "load"),
            roots=("load",),
            edges=(("extract", "load"),),
            tasks=(
                CompiledOrchestrationTask(
                    name="extract",
                    callable="demo.extract",
                    downstream_tasks=("load",),
                ),
                CompiledOrchestrationTask(
                    name="load",
                    callable="demo.load",
                    upstream_tasks=("extract",),
                ),
            ),
        )
