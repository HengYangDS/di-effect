"""Tests for orchestration export payload assembly."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NoReturn

import pytest

from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.export import build_export_payload
from di_effect_orchestration.runtime.export import build_provider_export_payload
from di_effect_orchestration.runtime.providers.registry import PROVIDER_AIRFLOW

# ============================================================================
# Private Helpers
# ============================================================================


@step(
    outputs=("value",),
    metadata={"quality.checks": ["row_count"]},
)
def extract() -> int:
    return 1


def _compile_source(
    spec: object, *, context: object = None, strict: object = True, defaults: object = None
) -> object:
    """Compile one reusable orchestration source for export-payload tests."""
    return compile_orchestration_source(
        spec,
        context,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults=defaults,
        strict=strict,
        profile="base",
        policy_engine=None,
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_export_payload_includes_pipeline_policy() -> None:
    spec = (
        pipeline("demo")
        .metadata({"audit.sink": "openlineage", "ownership.team": "data-platform"})
        .steps(extract)
        .build()
    )
    payload = build_export_payload(
        _compile_source(spec),
        pipeline_policy={"foo": "bar"},
    )
    assert payload["pipeline_policy"]["foo"] == "bar"


def test_build_export_payload_includes_root_projection() -> None:
    @step(outputs=("left",))
    def left() -> int:
        return 1

    @step(outputs=("right",))
    def right() -> int:
        return 2

    @step(inputs=("left", "right"))
    def join() -> int:
        return 3

    spec = pipeline("roots").steps(join, right, left).build()
    payload = build_export_payload(
        _compile_source(spec),
    )
    assert payload["roots"] == ("left", "right")


def test_build_export_payload_includes_run_context(run_context_factory: object) -> None:
    run_context = run_context_factory()
    spec = (
        pipeline("demo", run_context=run_context)
        .metadata({"run.context.required": True})
        .steps(extract)
        .build()
    )
    payload = build_export_payload(
        _compile_source(spec),
    )
    assert payload["run_context"]["run_id"] == "run_20260205_001"


def test_build_export_payload_includes_ir_artifacts(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DI_EFFECT_IR_CAS_ROOT", str(tmp_path))
    spec = pipeline("demo").steps(extract).build()
    payload = build_export_payload(
        _compile_source(spec),
    )
    assert sorted(payload["ir"]["envelope"]) == [
        "pipeline.ir.hash",
        "policy.profile",
        "policy.registry.version",
    ]
    assert payload["ir"]["envelope"]["pipeline.ir.hash"] == payload["ir"]["cas"]["hash"]


def test_build_export_payload_reuses_precompiled_source(monkeypatch: pytest.MonkeyPatch) -> None:
    spec = pipeline("demo").steps(extract).build()
    compiled = _compile_source(spec)

    payload = build_export_payload(
        compiled,
    )

    assert payload["name"] == "demo"
    assert payload["order"] == ("extract",)


def test_build_provider_export_payload_projects_compiled_provider_policy() -> None:
    spec = (
        pipeline("demo")
        .metadata({"audit.sink": "openlineage", "ownership.team": "data-platform"})
        .steps(extract)
        .build()
    )

    payload = build_provider_export_payload(
        _compile_source(
            spec,
            defaults={"resource.queue": "etl", "resource.concurrency": 4},
        ),
        provider=PROVIDER_AIRFLOW,
    )

    assert payload["pipeline_policy"] == {
        "pool": "etl",
        "pool_slots": 4,
    }
    assert payload["tasks"][0]["policy"] == {
        "pool": "etl",
        "pool_slots": 4,
    }


def test_build_provider_export_payload_omits_empty_pipeline_policy() -> None:
    spec = (
        pipeline("demo")
        .metadata({"audit.sink": "openlineage", "ownership.team": "data-platform"})
        .steps(extract)
        .build()
    )

    payload = build_provider_export_payload(
        _compile_source(spec),
        provider=PROVIDER_AIRFLOW,
    )

    assert sorted(payload) == [
        "assets",
        "backfill",
        "context",
        "description",
        "edges",
        "governance",
        "ir",
        "issues",
        "lineage",
        "name",
        "order",
        "pipeline_metadata",
        "roots",
        "run_context",
        "schedule",
        "tasks",
        "trigger",
    ]


def test_build_export_payload_rejects_raw_pipeline_specs() -> None:
    spec = pipeline("demo").steps(extract).build()

    with pytest.raises(TypeError, match="CompiledOrchestrationSource"):
        build_export_payload(
            spec,
        )


def test_build_provider_export_payload_rejects_raw_pipeline_specs() -> None:
    spec = pipeline("demo").steps(extract).build()

    with pytest.raises(TypeError, match="CompiledOrchestrationSource"):
        build_provider_export_payload(
            spec,
            provider=PROVIDER_AIRFLOW,
        )


def test_build_export_payload_custom_step_exporter_preserves_compiled_assets() -> None:
    @step(outputs=("ds://orders/raw",))
    def extract_orders() -> int:
        return 1

    spec = (
        pipeline("assets")
        .metadata(
            {
                "dataset.id": "ds://orders/raw",
                "release.version": "2026.1",
            }
        )
        .steps(extract_orders)
        .build()
    )

    def _exporter(task_payload: object) -> object:
        payload = dict(task_payload)
        payload["provider"] = "demo"
        return payload

    payload = build_export_payload(
        _compile_source(spec),
        step_exporter=_exporter,
    )

    assert payload["tasks"][0]["provider"] == "demo"
    assert payload["tasks"][0]["assets"]["outputs"] == (
        {
            "name": "ds://orders/raw",
            "key": ("orders", "raw"),
            "kind": "dataset",
        },
    )


def test_build_export_payload_custom_step_exporter_cannot_override_compiled_fields() -> None:
    @step(outputs=("ds://orders/raw",))
    def extract_orders() -> int:
        return 1

    spec = (
        pipeline("assets_guard")
        .metadata(
            {
                "dataset.id": "ds://orders/raw",
                "release.version": "2026.1",
            }
        )
        .steps(extract_orders)
        .build()
    )

    def _exporter(_task_payload: object) -> object:
        return {
            "callable": "forbidden.override",
            "assets": {"inputs": (), "outputs": ()},
            "provider": "demo",
        }

    payload = build_export_payload(
        _compile_source(spec),
        step_exporter=_exporter,
    )

    assert payload["tasks"][0]["provider"] == "demo"
    assert (
        payload["tasks"][0]["callable"]
        == f"{extract_orders.__module__}.{extract_orders.__qualname__}"
    )
    assert payload["tasks"][0]["assets"]["outputs"] == (
        {
            "name": "ds://orders/raw",
            "key": ("orders", "raw"),
            "kind": "dataset",
        },
    )


def test_build_export_payload_custom_step_exporter_does_not_walk_pipeline_spec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spec = pipeline("demo").steps(extract).build()
    compiled = _compile_source(spec)

    def _unexpected_callable_for_task(_self: object, _name: object) -> NoReturn:
        raise AssertionError("build_export_payload() should not resolve source callables")

    monkeypatch.setattr(type(compiled), "callable_for_task", _unexpected_callable_for_task)

    payload = build_export_payload(
        compiled,
        step_exporter=lambda task_payload: {
            "provider": "demo",
            "task_id": task_payload["task_id"],
        },
    )

    assert payload["tasks"][0]["provider"] == "demo"


def test_build_provider_export_payload_does_not_walk_pipeline_spec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spec = pipeline("demo").steps(extract).build()
    compiled = _compile_source(spec)

    def _unexpected_callable_for_task(_self: object, _name: object) -> NoReturn:
        raise AssertionError("build_provider_export_payload() should not resolve source callables")

    monkeypatch.setattr(type(compiled), "callable_for_task", _unexpected_callable_for_task)

    payload = build_provider_export_payload(
        compiled,
        provider=PROVIDER_AIRFLOW,
    )

    assert payload["tasks"][0]["policy"] == {}


def test_build_export_payload_uses_compile_time_context(adapter_context_factory: object) -> None:
    spec = pipeline("demo").steps(extract).build()
    context = adapter_context_factory(run_id="run_001", task_id="task_001")

    payload = build_export_payload(
        _compile_source(spec, context=context),
    )

    assert payload["context"]["run_id"] == "run_001"
    assert payload["context"]["task_id"] == "task_001"
