"""Adapter-internal orchestration export helpers.

Responsibility: assemble deterministic adapter payloads from canonical compiled sources.
Usage: use from orchestration runtime and platform adapter layers.
Boundary: does not run schedulers and is not a general external call surface.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from typing import cast

from di_effect_data.runtime.context import AdapterContext
from di_effect_orchestration.runtime.compiled.plan import CompiledOrchestrationTask
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource

# ============================================================================
# Definition Bindings
# ============================================================================

_StepExporter = Callable[[Mapping[str, object]], Mapping[str, object]]

# ============================================================================
# Public API
# ============================================================================


def derive_run_id(
    metadata: Mapping[str, object],
    context: AdapterContext | None,
) -> str | None:
    """Derive a deterministic run identifier from metadata/context."""
    if context is not None and context.run_id:
        return context.run_id
    if metadata.get("trigger.type") == "event" and metadata.get("trigger.event"):
        return "event:{}".format(metadata["trigger.event"])
    value = metadata.get("run.id")
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def build_export_payload(
    source: CompiledOrchestrationSource,
    *,
    step_exporter: _StepExporter | None = None,
    pipeline_policy: Mapping[str, object] | None = None,
) -> Mapping[str, object]:
    """Build a deterministic export payload from one compiled orchestration source."""
    if not isinstance(source, CompiledOrchestrationSource):
        raise TypeError(
            "source must be a CompiledOrchestrationSource; "
            "call compile_orchestration_source() first"
        )
    payload = dict(source.to_payload())
    tasks = []
    task_payloads = payload.get("tasks", ())
    if not isinstance(task_payloads, (list, tuple)):
        task_payloads = ()
    for task_payload in task_payloads:
        if not isinstance(task_payload, Mapping):
            continue
        compiled_task = dict(cast("Mapping[str, object]", task_payload))
        exported_payload = dict(compiled_task)
        if step_exporter is not None:
            exported_payload.update(
                {
                    key: value
                    for key, value in dict(step_exporter(compiled_task)).items()
                    if key not in compiled_task
                }
            )
        tasks.append(exported_payload)
    payload["tasks"] = tuple(tasks)

    if pipeline_policy:
        to_dict = getattr(pipeline_policy, "to_dict", None)
        payload["pipeline_policy"] = to_dict() if callable(to_dict) else dict(pipeline_policy)

    return payload


def build_provider_export_payload(
    source: CompiledOrchestrationSource,
    *,
    provider: str,
) -> Mapping[str, object]:
    """Build one provider-shaped dict export directly from compiled provider facets."""
    if not isinstance(source, CompiledOrchestrationSource):
        raise TypeError(
            "source must be a CompiledOrchestrationSource; "
            "call compile_orchestration_source() first"
        )
    payload = dict(source.to_payload())
    payload["tasks"] = tuple(
        _provider_task_payload(task, provider) for task in source.plan.ordered_tasks()
    )

    pipeline_policy = source.plan.provider_policy(provider)
    if pipeline_policy:
        payload["pipeline_policy"] = pipeline_policy

    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _provider_task_payload(
    task: CompiledOrchestrationTask,
    provider: str,
) -> Mapping[str, object]:
    """Return one provider-shaped task payload from one compiled task model."""
    payload = dict(task.to_payload())
    payload["policy"] = task.provider_policy(provider)
    return payload
