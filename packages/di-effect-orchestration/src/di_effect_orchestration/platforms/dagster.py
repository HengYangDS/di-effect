"""Dagster adapter for di-effect orchestration exports.

Responsibility: Adapt canonical orchestration plans into Dagster payloads and jobs.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
from annotationlib import Format
from collections.abc import Callable
from collections.abc import Mapping
from typing import cast

import attrs

from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.runtime.sdk.boundary import call_sdk
from di_effect_core.runtime.sdk.boundary import import_sdk
from di_effect_core.runtime.sdk.boundary import optional_sdk_attr
from di_effect_core.runtime.sdk.boundary import signature_parameters
from di_effect_core.runtime.sdk.boundary import supported_kwargs
from di_effect_orchestration.contracts.adapters import AdapterManifest
from di_effect_orchestration.runtime.compiled.plan import CompiledOrchestrationTask
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource
from di_effect_orchestration.runtime.export import build_provider_export_payload
from di_effect_orchestration.runtime.projection_bundle import OrchestrationProjectionBundle
from di_effect_orchestration.runtime.projection_bundle import build_projection_bundle
from di_effect_orchestration.runtime.providers.dependencies import require_provider_dependency
from di_effect_orchestration.runtime.providers.projection.formats import (
    provider_default_export_format,
)
from di_effect_orchestration.runtime.providers.projection.formats import (
    resolve_provider_export_format,
)
from di_effect_orchestration.runtime.providers.projection.manifests import provider_manifest
from di_effect_orchestration.runtime.providers.registry import PROVIDER_DAGSTER

# ============================================================================
# Public API
# ============================================================================


@attrs.define(slots=True)
class DagsterAdapter:
    """Dagster adapter with deterministic projection outputs."""

    export_format: str = provider_default_export_format(PROVIDER_DAGSTER)

    def manifest(self) -> AdapterManifest:
        """Return adapter manifest metadata."""
        return provider_manifest(PROVIDER_DAGSTER)

    def export(
        self,
        source: CompiledOrchestrationSource,
        *,
        export_format: str | None = None,
    ) -> object:
        """Project one compiled orchestration source into Dagster artifacts."""
        if not isinstance(source, CompiledOrchestrationSource):
            raise TypeError(
                "DagsterAdapter.export() requires a CompiledOrchestrationSource; "
                "call compile_orchestration_source() first"
            )
        fmt = resolve_provider_export_format(
            PROVIDER_DAGSTER,
            export_format,
            configured=self.export_format,
        )
        if fmt == "job":
            return _build_dagster_job(source)
        if fmt == "definitions":
            return _build_dagster_definitions(source)
        return build_provider_export_payload(
            source,
            provider=PROVIDER_DAGSTER,
        )


def build_dagster_projection_bundle(
    source: CompiledOrchestrationSource,
    *,
    include_job: bool = False,
) -> OrchestrationProjectionBundle:
    """Return Dagster definitions-first projections for one compiled source."""
    adapters = {"definitions": DagsterAdapter(export_format="definitions")}
    if include_job:
        adapters["job"] = DagsterAdapter(export_format="job")
    return build_projection_bundle(source, adapters=adapters)


def merge_dagster_definitions(definitions_exports: tuple[object, ...]) -> object:
    """Return one Dagster Definitions surface merged from many compiled projections."""
    normalized = tuple(item for item in definitions_exports if item is not None)
    if not normalized:
        raise ValueError("definitions_exports must contain at least one Definitions object")
    if len(normalized) == 1:
        return normalized[0]
    definitions_cls = type(normalized[0])
    merge_method = getattr(definitions_cls, "merge", None)
    if callable(merge_method):
        return merge_method(*normalized)
    return definitions_cls(
        **supported_kwargs(
            definitions_cls,
            {
                "assets": _merge_definition_sequences(normalized, "assets"),
                "asset_checks": _merge_definition_sequences(normalized, "asset_checks"),
                "jobs": _merge_definition_sequences(normalized, "jobs"),
                "resources": _merge_definition_mappings(normalized, "resources"),
                "schedules": _merge_definition_sequences(normalized, "schedules"),
                "sensors": _merge_definition_sequences(normalized, "sensors"),
            },
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_dagster() -> object:
    """Ensure the Dagster optional dependency is available."""
    return require_provider_dependency(PROVIDER_DAGSTER, feature="dagster", label="dagster")


def _build_dagster_job(source: CompiledOrchestrationSource) -> object:
    """Build a Dagster job directly from one compiled source."""
    _ensure_dagster()
    plan = source.plan
    try:
        dagster = import_sdk("dagster", label="Dagster")
        dependency_cls = dagster.DependencyDefinition
        graph_definition_cls = dagster.GraphDefinition
        in_cls = dagster.In
        out_cls = dagster.Out
        op_decorator = dagster.op
    except (AttributeError, ImportError) as exc:
        raise DependencyError(f"Dagster import failed: {exc}") from exc

    dataset_producers = _dataset_producers(plan.ordered_tasks())

    for task in plan.ordered_tasks():
        _require_step_input_parameters(task, source.callable_for_task(task.name))

    ops = {}
    for task in plan.ordered_tasks():
        ops[task.name] = _build_step_op(
            task=task,
            step_fn=source.callable_for_task(task.name),
            upstreams=task.upstream_tasks,
            dataset_producers=dataset_producers,
            op_decorator=op_decorator,
            in_cls=in_cls,
            out_cls=out_cls,
        )

    dependencies = {}
    for task in plan.ordered_tasks():
        upstreams = task.upstream_tasks
        if not upstreams:
            continue
        dependencies[task.name] = {upstream: dependency_cls(upstream) for upstream in upstreams}

    graph = graph_definition_cls(
        **supported_kwargs(
            graph_definition_cls,
            {
                "name": plan.name,
                "node_defs": [ops[name] for name in plan.order],
                "dependencies": dependencies,
            },
        )
    )
    return graph.to_job(
        **supported_kwargs(
            graph.to_job,
            {
                "name": plan.name,
                "run_tags": plan.provider_policy(PROVIDER_DAGSTER).get("run_tags"),
            },
        )
    )


def _build_dagster_definitions(
    source: CompiledOrchestrationSource,
) -> object:
    """Build Dagster definitions directly from one compiled source."""
    _ensure_dagster()
    try:
        dagster = import_sdk("dagster", label="Dagster")
        definitions_cls = dagster.Definitions
        schedule_cls = optional_sdk_attr(dagster, "ScheduleDefinition")
        sensor_cls = optional_sdk_attr(dagster, "SensorDefinition")
        run_request_cls = optional_sdk_attr(dagster, "RunRequest")
    except (AttributeError, ImportError) as exc:
        raise DependencyError(f"Dagster import failed: {exc}") from exc

    job = _build_dagster_job(source)
    schedules = []
    schedule = _build_schedule_definition(schedule_cls, job, source.plan.schedule)
    if schedule is not None:
        schedules.append(schedule)
    sensors = []
    sensor = _build_event_sensor_definition(sensor_cls, run_request_cls, job, source)
    if sensor is not None:
        sensors.append(sensor)
    return definitions_cls(
        **supported_kwargs(
            definitions_cls,
            {
                "jobs": [job],
                "schedules": schedules,
                "sensors": sensors,
            },
        )
    )


def _merge_definition_sequences(definitions_exports: tuple[object, ...], attr_name: str) -> list:
    """Return concatenated list-like definition attributes."""
    merged = []
    for item in definitions_exports:
        values = getattr(item, attr_name, None)
        if not values:
            continue
        merged.extend(list(values))
    return merged


def _merge_definition_mappings(definitions_exports: tuple[object, ...], attr_name: str) -> dict:
    """Return merged mapping-shaped definition attributes."""
    merged = {}
    for item in definitions_exports:
        values = getattr(item, attr_name, None)
        if not isinstance(values, Mapping):
            continue
        merged.update(dict(values))
    return merged


def _build_schedule_definition(
    schedule_cls: object, job: object, cron_schedule: str | None
) -> object | None:
    """Build a Dagster schedule definition when the SDK supports it."""
    if schedule_cls is None or not cron_schedule:
        return None
    kwargs = {
        "cron_schedule": cron_schedule,
        "name": "{}_schedule".format(getattr(job, "name", "job")),
    }
    parameters = signature_parameters(schedule_cls)
    if "job" in parameters:
        kwargs["job"] = job
    elif "job_name" in parameters:
        kwargs["job_name"] = getattr(job, "name", "job")
    return call_sdk(schedule_cls, **supported_kwargs(schedule_cls, kwargs))


def _build_event_sensor_definition(
    sensor_cls: object,
    run_request_cls: object,
    job: object,
    source: CompiledOrchestrationSource,
) -> object | None:
    """Build a Dagster event sensor definition for event-triggered compiled plans."""
    trigger = source.plan.trigger
    if sensor_cls is None or run_request_cls is None or trigger.kind != "event":
        return None

    def _evaluate(context: object) -> object:
        partition_key = _context_value(context, "partition_key") or trigger.partition_key
        event_id = _context_value(context, "event_id")
        run_key = _dagster_event_run_key(event_id, partition_key) if event_id else trigger.run_key
        kwargs = {
            "run_key": run_key,
            "partition_key": partition_key,
            "tags": {
                "di-effect.trigger.kind": trigger.kind,
                "di-effect.trigger.source": trigger.source,
                "di-effect.trigger.event": trigger.event,
            },
        }
        return call_sdk(run_request_cls, **supported_kwargs(run_request_cls, kwargs))

    # Dagster accepts exactly one of `job`, `jobs`, `job_name` and `asset_selection`.
    kwargs = {
        "name": f"{source.plan.name}_event_sensor",
        "evaluation_fn": _evaluate,
        "job": job,
    }
    return call_sdk(sensor_cls, **supported_kwargs(sensor_cls, kwargs))


def _build_step_op(
    *,
    task: CompiledOrchestrationTask,
    step_fn: Callable[..., object],
    upstreams: tuple[str, ...],
    dataset_producers: Mapping[str, str],
    op_decorator: object,
    in_cls: object,
    out_cls: object,
) -> object:
    """Build one Dagster op from one compiled task."""
    ins = {upstream: call_sdk(in_cls) for upstream in upstreams}
    out_value = call_sdk(out_cls)

    def _run_op(**kwargs: object) -> object:
        ordered_inputs = []
        for input_name in task.inputs:
            producer = dataset_producers.get(input_name)
            if producer is not None and producer in kwargs:
                ordered_inputs.append(kwargs[producer])
        if task.io_kind != "compute":
            return {
                "task_id": task.name,
                "io_kind": task.io_kind,
                "inputs": tuple(ordered_inputs),
            }
        return call_sdk(step_fn, *ordered_inputs)

    decorator = call_sdk(
        op_decorator,
        **supported_kwargs(
            op_decorator,
            {
                "name": task.name,
                "ins": ins,
                "out": out_value,
                "tags": task.provider_policy(PROVIDER_DAGSTER).get("run_tags"),
            },
        ),
    )
    return call_sdk(decorator, _run_op)


def _require_step_input_parameters(
    task: CompiledOrchestrationTask,
    step_fn: Callable[..., object],
) -> None:
    """Refuse a compute step whose callable cannot take its compiled inputs positionally."""
    if task.io_kind != "compute":
        return
    try:
        signature = inspect.signature(step_fn, annotation_format=Format.FORWARDREF)
    except TypeError, ValueError:
        return
    try:
        signature.bind(*([None] * len(task.inputs)))
    except TypeError as exc:
        raise ValueError(
            f"Dagster step '{task.name}' callable cannot take its {len(task.inputs)} input(s) "
            f"{task.inputs!r} as positional arguments: {exc}"
        ) from exc


def _dataset_producers(tasks: tuple[CompiledOrchestrationTask, ...]) -> Mapping[str, str]:
    """Return the step that produces each logical dataset output."""
    producers = {}
    for task in tasks:
        for output_name in task.outputs:
            producers[output_name] = task.name
    return producers


def _context_value(context: object, key: str) -> str | None:
    """Return a string value from a Dagster sensor context-like object."""
    if context is None:
        return None
    value = (
        cast("Mapping[object, object]", context).get(key)
        if isinstance(context, Mapping)
        else getattr(context, key, None)
    )
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _dagster_event_run_key(event_id: str | None, partition_key: str | None) -> str | None:
    """Return the deterministic event run key used by Dagster sensors."""
    if not event_id:
        return None
    return f"{event_id}:{partition_key}" if partition_key else event_id
