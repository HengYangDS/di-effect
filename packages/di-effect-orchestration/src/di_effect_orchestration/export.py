"""Orchestration export helpers.

Responsibility: Export pipeline specs for orchestration tools.
Usage: Use to serialize workflows for external orchestrators.
Boundary: Does not run schedulers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Mapping
from typing import Optional

from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.ir.runtime import emit_pipeline_ir
from di_effect_data.metadata_registry.constants import LEVEL_ERROR
from di_effect_data.metadata_registry.merge import merge_metadata
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.policy.resolution import resolve_step_metadata
from di_effect_data.runtime import AdapterContext

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'base_task_payload',
    'build_export_payload',
    'callable_ref',
    'derive_run_id',
]

# ============================================================================
# Types and Constants
# ============================================================================

StepExporter = Callable[[StepSpec, Mapping[str, object]], Mapping[str, object]]

# ============================================================================
# Public API
# ============================================================================


def callable_ref(fn: object) -> str:
    """Return a deterministic string reference for a callable.

    Args:
        fn (object): Callable-like object to identify.

    Returns:
        str: Deterministic module-qualified callable reference.
    """
    module = getattr(fn, '__module__', 'unknown')
    module_name = module.rsplit('.', 1)[-1]
    name = getattr(fn, '__qualname__', getattr(fn, '__name__', 'callable'))
    return f'{module_name}.{name}'


def derive_run_id(
    metadata: Mapping[str, object],
    context: Optional[AdapterContext],
) -> Optional[str]:
    """Derive a deterministic run identifier from metadata/context.

    Args:
        metadata (Mapping[str, object]): Pipeline metadata payload.
        context (Optional[AdapterContext]): Optional adapter runtime context.

    Returns:
        Optional[str]: Derived run identifier, or None when unavailable.
    """
    if context and context.run_id:
        return context.run_id
    if metadata.get('trigger.type') == 'event':
        event_id = metadata.get('trigger.event')
        if event_id:
            return f'event:{event_id}'
    return None


def base_task_payload(step: StepSpec, metadata: Mapping[str, object]) -> dict:
    """Build the base task payload shared across adapter exports.

    Args:
        step (StepSpec): Pipeline step specification.
        metadata (Mapping[str, object]): Resolved step metadata payload.

    Returns:
        dict: Base task payload for orchestration adapters.
    """
    return {
        'task_id': step.name,
        'callable': callable_ref(step.fn),
        'inputs': step.inputs,
        'outputs': step.outputs,
        'retries': step.retries,
        'timeout_s': step.timeout_s,
        'tags': step.tags,
        'metadata': dict(metadata),
        'run_context': step.run_context.to_payload() if step.run_context else None,
    }


def build_export_payload(
    spec: PipelineSpec,
    context: Optional[AdapterContext],
    *,
    registry: MetadataRegistry,
    defaults: Optional[Mapping[str, object]],
    strict: bool,
    profile: Optional[str],
    policy_engine: Optional[PolicyEngine],
    step_exporter: StepExporter,
    pipeline_policy: Optional[Mapping[str, object]] = None,
) -> Mapping[str, object]:
    """Build a deterministic export payload for adapter-specific exports.

    Args:
        spec (PipelineSpec): Pipeline specification to export.
        context (Optional[AdapterContext]): Optional adapter runtime context.
        registry (MetadataRegistry): Metadata registry used for validation and IR.
        defaults (Optional[Mapping[str, object]]): Default metadata to merge into
            pipeline and step metadata.
        strict (bool): Whether validation errors should fail export.
        profile (Optional[str]): Optional metadata validation profile.
        policy_engine (Optional[PolicyEngine]): Optional policy engine override.
        step_exporter (StepExporter): Adapter-specific step export function.
        pipeline_policy (Optional[Mapping[str, object]]): Optional pipeline-level
            policy payload to attach to the export.

    Returns:
        Mapping[str, object]: Export payload for adapter-specific exports.

    Raises:
        ValueError: When strict validation fails for pipeline/step metadata.
        RuntimeError: Raised when IR emission fails.
    """
    issues = spec.validate(
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )

    pipeline_meta = merge_metadata(None, spec.metadata.to_dict(), defaults=defaults)
    run_id = derive_run_id(pipeline_meta.to_dict(), context)

    tasks = []
    conflict_issues = []
    for step in spec.ordered_steps():
        merged, step_issues = resolve_step_metadata(
            spec.metadata.to_dict(),
            step.metadata.to_dict(),
            defaults=defaults,
            step_timeout_s=step.timeout_s,
            strict=strict,
        )
        conflict_issues.extend(step_issues)
        tasks.append(step_exporter(step, merged.to_dict()))

    if conflict_issues:
        issues.extend(conflict_issues)

    if strict:
        errors = [issue for issue in issues if issue.level == LEVEL_ERROR]
        if errors:
            message = '; '.join(issue.message for issue in errors)
            raise ValueError(message)

    try:
        ir_artifacts = emit_pipeline_ir(
            spec,
            registry=registry,
            profile=profile,
        )
    except Exception as exc:
        raise RuntimeError('IR emission failed') from exc

    payload = {
        'name': spec.name,
        'order': spec.ordered_step_names(),
        'edges': spec.deterministic_edges(),
        'pipeline_metadata': pipeline_meta.to_dict(),
        'run_context': spec.run_context.to_payload() if spec.run_context else None,
        'tasks': tuple(tasks),
        'context': {
            'run_id': run_id,
            'task_id': context.task_id if context else None,
            'schedule_time': context.schedule_time if context else None,
            'attempt': context.attempt if context else 1,
            'upstream_tasks': context.upstream_tasks if context else (),
        },
        'issues': tuple(issues),
    }

    payload['ir'] = ir_artifacts

    if pipeline_policy:
        to_dict = getattr(pipeline_policy, 'to_dict', None)
        payload['pipeline_policy'] = to_dict() if callable(to_dict) else dict(pipeline_policy)

    return payload
