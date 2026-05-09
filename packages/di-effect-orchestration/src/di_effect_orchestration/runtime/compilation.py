"""Canonical external-orchestrator compilation plan.

Responsibility: Compile adapter-facing orchestration semantics from ``PipelineSpec`` once.
Usage: Import from orchestration adapters and focused export tests.
Boundary: Adapter-facing compilation only; provider projection and durable execution live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.ir.execution.emit import emit_pipeline_ir
from di_effect_data.metadata.merge import merge_metadata
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata.validation.issue_levels import LEVEL_ERROR
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.policy.resolution.step import resolve_step_metadata
from di_effect_data.runtime.context import AdapterContext
from di_effect_orchestration.runtime.compiled.artifacts import CompiledAssetBinding
from di_effect_orchestration.runtime.compiled.artifacts import CompiledOrchestrationTrigger
from di_effect_orchestration.runtime.compiled.plan import CompiledOrchestrationPlan
from di_effect_orchestration.runtime.compiled.plan import CompiledOrchestrationTask
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource
from di_effect_orchestration.runtime.providers.policies import compile_provider_policies

# ============================================================================
# Types and Constants
# ============================================================================

_DATASET_SCHEME = 'ds://'

# ============================================================================
# Public API
# ============================================================================


def callable_ref(fn: object) -> str:
    """Return a deterministic string reference for a callable-like object."""
    module_name = getattr(fn, '__module__', 'unknown')
    callable_name = getattr(fn, '__qualname__', getattr(fn, '__name__', 'callable'))
    return f'{module_name}.{callable_name}'


def compile_orchestration_plan(
    spec: PipelineSpec,
    context: Optional[AdapterContext],
    *,
    registry: Optional[MetadataRegistry] = None,
    defaults: Optional[Mapping[str, object]] = None,
    strict: bool = True,
    profile: Optional[str] = 'base',
    policy_engine: Optional[PolicyEngine] = None,
) -> CompiledOrchestrationPlan:
    """Compile adapter-facing orchestration semantics from ``PipelineSpec``."""
    registry = registry or DEFAULT_METADATA_REGISTRY
    issues = list(
        spec.validate(
            registry=registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )
    )
    pipeline_meta = merge_metadata(None, spec.metadata.to_dict(), defaults=defaults).to_dict()
    graph_projection = spec.graph_projection()
    edges = cast(Tuple[Tuple[str, str], ...], graph_projection['edges'])
    upstream_map, downstream_map = _dependency_maps(edges)
    trigger = _build_trigger(pipeline_meta, spec.schedule, context)
    context_payload = _context_payload(context, trigger, pipeline_meta)

    tasks = []
    for step in spec.ordered_steps():
        resolved_meta, step_issues = resolve_step_metadata(
            spec.metadata.to_dict(),
            step.metadata.to_dict(),
            defaults=defaults,
            step_timeout_s=step.timeout_s,
            strict=strict,
        )
        issues.extend(step_issues)
        tasks.append(
            CompiledOrchestrationTask(
                name=step.name,
                callable=callable_ref(step.fn),
                inputs=step.inputs,
                outputs=step.outputs,
                upstream_tasks=tuple(upstream_map.get(step.name, ())),
                downstream_tasks=tuple(downstream_map.get(step.name, ())),
                retries=step.retries,
                timeout_s=step.timeout_s,
                tags=step.tags,
                metadata=resolved_meta.to_dict(),
                provider_policies=compile_provider_policies(resolved_meta.to_dict()),
                run_context=_run_context_payload(spec, step),
                io_kind=_io_kind(resolved_meta.to_dict()),
                asset_inputs=_asset_bindings(step.inputs),
                asset_outputs=_asset_bindings(step.outputs),
            )
        )

    if strict:
        errors = [item for item in issues if getattr(item, 'level', None) == LEVEL_ERROR]
        if errors:
            raise ValueError('; '.join(item.message for item in errors))

    try:
        ir_artifacts = emit_pipeline_ir(spec, registry=registry, profile=profile)
    except Exception as exc:
        raise RuntimeError('IR emission failed') from exc

    return CompiledOrchestrationPlan(
        name=spec.name,
        description=_optional_str(pipeline_meta.get('description')),
        schedule=spec.schedule,
        order=cast(Tuple[str, ...], graph_projection['order']),
        edges=edges,
        roots=cast(Tuple[str, ...], graph_projection['roots']),
        metadata=pipeline_meta,
        provider_policies=compile_provider_policies(pipeline_meta),
        trigger=trigger,
        governance=_governance_payload(spec, pipeline_meta),
        context=context_payload,
        run_context=spec.run_context.to_payload() if spec.run_context is not None else None,
        tasks=tuple(tasks),
        issues=tuple(issues),
        ir=ir_artifacts,
    )


def compile_orchestration_source(
    spec: PipelineSpec,
    context: Optional[AdapterContext],
    *,
    registry: Optional[MetadataRegistry] = None,
    defaults: Optional[Mapping[str, object]] = None,
    strict: bool = True,
    profile: Optional[str] = 'base',
    policy_engine: Optional[PolicyEngine] = None,
) -> CompiledOrchestrationSource:
    """Compile one reusable source for multiple adapter projections."""
    plan = compile_orchestration_plan(
        spec,
        context,
        registry=registry,
        defaults=defaults,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )
    return CompiledOrchestrationSource(plan, _task_callables(spec))


# ============================================================================
# Private Helpers
# ============================================================================


def _asset_bindings(names: Sequence[str]) -> Tuple[CompiledAssetBinding, ...]:
    """Return normalized lineage bindings for logical inputs or outputs."""
    return tuple(_asset_binding(name) for name in names or ())


def _task_callables(spec: PipelineSpec) -> Mapping[str, object]:
    """Return executable callables keyed by compiled task name."""
    return {step.name: step.fn for step in spec.ordered_steps()}


def _asset_binding(name: str) -> CompiledAssetBinding:
    """Build one asset binding."""
    raw_name = normalize_non_empty_str(name, field='asset name')
    if raw_name.startswith(_DATASET_SCHEME):
        key = _asset_key_segments(raw_name[len(_DATASET_SCHEME) :])
        return CompiledAssetBinding(name=raw_name, key=key, kind='dataset')
    if '://' in raw_name:
        scheme, remainder = raw_name.split('://', 1)
        key = (
            normalize_non_empty_str(scheme, field='scheme'),
            *_asset_key_segments(remainder),
        )
        return CompiledAssetBinding(name=raw_name, key=key, kind='uri')
    return CompiledAssetBinding(name=raw_name, key=_asset_key_segments(raw_name), kind='value')


def _asset_key_segments(value: str) -> Tuple[str, ...]:
    """Normalize one logical asset key into stable segments."""
    segments = []
    for chunk in value.split('/'):
        parts = [part for part in re.split(r'[.:]', chunk) if part]
        for part in parts:
            normalized = re.sub(r'[^0-9A-Za-z_]+', '_', part.strip().replace('-', '_'))
            normalized = normalized.strip('_')
            if normalized:
                segments.append(normalized)
    return tuple(segments or ('asset',))


def _build_trigger(
    metadata: Mapping[str, object],
    schedule: Optional[str],
    context: Optional[AdapterContext],
) -> CompiledOrchestrationTrigger:
    """Compile trigger semantics from pipeline metadata and adapter context."""
    trigger_type = _optional_str(metadata.get('trigger.type'))
    trigger_source = _optional_str(metadata.get('trigger.source'))
    trigger_event = _optional_str(metadata.get('trigger.event'))
    if trigger_type == 'event':
        return CompiledOrchestrationTrigger(
            kind='event',
            source=trigger_source,
            event=trigger_event,
            partition_key=_optional_str(metadata.get('partition.key')),
            partition_granularity=_optional_str(metadata.get('partition.granularity')),
            partition_timezone=_optional_str(metadata.get('partition.timezone')),
            backfill_window=_optional_str(metadata.get('backfill.window')),
            backfill_event_window=_optional_str(metadata.get('backfill.event_window')),
            dedup_key=_optional_str(metadata.get('backfill.dedup_key')),
            late_policy=_optional_str(metadata.get('backfill.late_policy')),
            run_key=_event_run_key(metadata, trigger_event, context),
        )
    if schedule:
        return CompiledOrchestrationTrigger(
            kind='schedule',
            schedule=schedule,
            partition_key=_optional_str(metadata.get('partition.key')),
            partition_granularity=_optional_str(metadata.get('partition.granularity')),
            partition_timezone=_optional_str(metadata.get('partition.timezone')),
            backfill_window=_optional_str(metadata.get('backfill.window')),
        )
    return CompiledOrchestrationTrigger(kind='manual')


def _context_payload(
    context: Optional[AdapterContext],
    trigger: CompiledOrchestrationTrigger,
    metadata: Mapping[str, object],
) -> Mapping[str, object]:
    """Build the normalized adapter context payload."""
    return {
        'run_id': _derive_run_id(metadata, context, trigger),
        'task_id': context.task_id if context is not None else None,
        'schedule_time': context.schedule_time if context is not None else None,
        'attempt': context.attempt if context is not None else 1,
        'upstream_tasks': context.upstream_tasks if context is not None else (),
        'run_key': trigger.run_key,
    }


def _dependency_maps(
    edges: Sequence[Tuple[str, str]],
) -> Tuple[Mapping[str, Tuple[str, ...]], Mapping[str, Tuple[str, ...]]]:
    """Build deterministic upstream and downstream maps from edges."""
    upstream_map: Dict[str, List[str]] = {}
    downstream_map: Dict[str, List[str]] = {}
    for upstream, downstream in edges:
        upstream_map.setdefault(downstream, []).append(upstream)
        upstream_map.setdefault(upstream, [])
        downstream_map.setdefault(upstream, []).append(downstream)
        downstream_map.setdefault(downstream, [])
    return (
        {name: tuple(sorted(values)) for name, values in upstream_map.items()},
        {name: tuple(sorted(values)) for name, values in downstream_map.items()},
    )


def _derive_run_id(
    metadata: Mapping[str, object],
    context: Optional[AdapterContext],
    trigger: CompiledOrchestrationTrigger,
) -> Optional[str]:
    """Derive a deterministic run identifier from context or trigger metadata."""
    if trigger.kind == 'event':
        return trigger.run_key
    if context is not None and context.run_id:
        return context.run_id
    return _optional_str(metadata.get('run.id'))


def _event_run_key(
    metadata: Mapping[str, object],
    event: Optional[str],
    context: Optional[AdapterContext],
) -> Optional[str]:
    """Return a deterministic event-oriented run key template."""
    event_id = (
        _optional_str(metadata.get('event.id'))
        or (context.run_id if context is not None and context.run_id else None)
        or _optional_str(event)
    )
    if not event_id:
        return None
    partition = _optional_str(metadata.get('event.partition'))
    if partition:
        return f'{event_id}:{partition}'
    return event_id


def _governance_payload(spec: PipelineSpec, metadata: Mapping[str, object]) -> Mapping[str, object]:
    """Return governance fields shared by provider projections."""
    owner = spec.owner or _optional_str(metadata.get('catalog.owner'))
    return {
        'owner': owner,
        'ownership.team': _optional_str(metadata.get('ownership.team')),
        'ownership.contact': _optional_str(metadata.get('ownership.contact')),
        'audit.sink': _optional_str(metadata.get('audit.sink')),
        'release.version': _optional_str(metadata.get('release.version')),
        'tags': tuple(spec.tags),
        'mode': spec.mode,
    }


def _io_kind(metadata: Mapping[str, object]) -> str:
    """Return the step IO classification used by provider projections."""
    if 'source.type' in metadata:
        return 'source'
    if 'sink.type' in metadata:
        return 'sink'
    return 'compute'


def _optional_str(value: object) -> Optional[str]:
    """Return a stripped string value or ``None``."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _run_context_payload(spec: PipelineSpec, step: StepSpec) -> Optional[Mapping[str, object]]:
    """Return the effective run context payload for one step."""
    run_context = spec.run_context_for_step(step)
    if run_context is None:
        return None
    return run_context.to_payload()
