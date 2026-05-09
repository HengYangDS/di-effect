"""Prefect adapter for di-effect orchestration exports.

Responsibility: Adapt canonical orchestration plans into Prefect payloads and flows.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Tuple

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.boundaries.sdk import call_sdk
from di_effect_compat.runtime.boundaries.sdk import import_sdk
from di_effect_compat.runtime.boundaries.sdk import optional_int
from di_effect_compat.runtime.boundaries.sdk import supported_kwargs
from di_effect_core.exceptions.resolution.optional import DependencyError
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
from di_effect_orchestration.runtime.providers.registry import PROVIDER_PREFECT

# ============================================================================
# Public API
# ============================================================================


@attrs.define(slots=True)
class PrefectAdapter:
    """Prefect adapter with deterministic projection outputs."""

    export_format: str = provider_default_export_format(PROVIDER_PREFECT)

    def manifest(self) -> AdapterManifest:
        """Return adapter manifest metadata."""
        return provider_manifest(PROVIDER_PREFECT)

    def export(
        self,
        source: CompiledOrchestrationSource,
        *,
        export_format: Optional[str] = None,
    ) -> object:
        """Project one compiled orchestration source into Prefect artifacts."""
        if not isinstance(source, CompiledOrchestrationSource):
            raise TypeError(
                'PrefectAdapter.export() requires a CompiledOrchestrationSource; '
                'call compile_orchestration_source() first'
            )
        fmt = resolve_provider_export_format(
            PROVIDER_PREFECT,
            export_format,
            configured=self.export_format,
        )
        if fmt == 'flow':
            return _build_prefect_flow(source)
        if fmt == 'deployment':
            return _build_prefect_deployment(source)
        if fmt == 'registration':
            return build_prefect_deployment_registration_payload(_build_prefect_deployment(source))
        return build_provider_export_payload(
            source,
            provider=PROVIDER_PREFECT,
        )


def build_prefect_projection_bundle(
    source: CompiledOrchestrationSource,
    *,
    include_flow: bool = True,
) -> OrchestrationProjectionBundle:
    """Return Prefect control-plane projections for one compiled source."""
    adapters = {'deployment': PrefectAdapter(export_format='deployment')}
    if include_flow:
        adapters['flow'] = PrefectAdapter(export_format='flow')
    return build_projection_bundle(source, adapters=adapters)


def build_prefect_deployment_registration_payload(
    deployment: Mapping[str, object],
) -> Mapping[str, object]:
    """Return a Prefect registration payload carrying work-pool and automation intent."""
    payload = dict(deployment or {})
    return {
        'kind': 'prefect.deployment.registration',
        'name': payload.get('name'),
        'flow_name': payload.get('flow_name'),
        'deployment': payload,
        'work_pool': payload.get('work_pool'),
        'schedule': payload.get('schedule'),
        'concurrency_limit': payload.get('concurrency_limit'),
        'automation': payload.get('automation'),
    }


def register_prefect_deployment(
    deployment: Mapping[str, object],
    client: object,
) -> Mapping[str, object]:
    """Submit one deployment registration payload through a caller-owned Prefect client."""
    payload = build_prefect_deployment_registration_payload(deployment)
    response = _invoke_prefect_registration_client(client, payload)
    return {
        'registered': True,
        'payload': payload,
        'response': response,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_prefect() -> object:
    """Ensure the Prefect optional dependency is available."""
    return require_provider_dependency(PROVIDER_PREFECT, feature='prefect', label='prefect')


def _build_prefect_flow(
    source: CompiledOrchestrationSource,
) -> object:
    """Build a Prefect flow directly from one compiled source."""
    _ensure_prefect()
    plan = source.plan
    try:
        prefect = import_sdk('prefect', label='Prefect')
        prefect_flow = prefect.flow
        prefect_task = prefect.task
    except (AttributeError, ImportError) as exc:
        raise DependencyError(f'Prefect import failed: {exc}') from exc

    dataset_producers = _dataset_producers(plan.ordered_tasks())
    task_defs = {}
    for task in plan.ordered_tasks():
        task_defs[task.name] = _build_prefect_task(
            prefect_task,
            task,
            source.callable_for_task(task.name),
        )

    def _run_flow() -> Mapping[str, object]:
        task_results = {}
        dataset_values = {}
        for task in plan.ordered_tasks():
            task_def = task_defs[task.name]
            args = []
            for input_name in task.inputs:
                producer = dataset_producers.get(input_name)
                if producer is not None and producer in task_results:
                    args.append(task_results[producer])
            wait_for = [task_results[name] for name in task.upstream_tasks if name in task_results]
            result = _submit_prefect_task(task_def, args, wait_for)
            task_results[task.name] = result
            for output_name in task.outputs:
                dataset_values[output_name] = result
        return {
            'tasks': task_results,
            'datasets': dataset_values,
        }

    decorator = call_sdk(
        prefect_flow,
        **supported_kwargs(
            prefect_flow,
            {
                'name': plan.name,
                'timeout_seconds': plan.provider_policy(PROVIDER_PREFECT).get('timeout_s'),
            },
            drop_none=True,
        ),
    )
    return call_sdk(decorator, _run_flow)


def _build_prefect_task(
    prefect_task: object,
    task: CompiledOrchestrationTask,
    step_fn: Callable[..., object],
) -> object:
    """Build one Prefect task definition from a compiled task payload."""
    task_kwargs = {
        'name': task.name,
        'retries': task.retries,
        'timeout_seconds': _timeout_seconds(task),
    }

    def _run_task(*args: object) -> object:
        if task.io_kind != 'compute':
            return {
                'task_id': task.name,
                'io_kind': task.io_kind,
                'inputs': tuple(args),
            }
        return call_sdk(step_fn, *args)

    decorator = call_sdk(
        prefect_task, **supported_kwargs(prefect_task, task_kwargs, drop_none=True)
    )
    return call_sdk(decorator, _run_task)


def _build_prefect_deployment(
    source: CompiledOrchestrationSource,
) -> Mapping[str, object]:
    """Build a Prefect deployment-oriented payload directly from one compiled source."""
    trigger = source.plan.trigger.to_payload()
    policy = source.plan.provider_policy(PROVIDER_PREFECT)
    governance = source.plan.governance
    deployment = {
        'name': source.plan.name,
        'flow_name': source.plan.name,
        'schedule': source.plan.schedule,
        'work_pool': policy.get('work_pool'),
        'concurrency_limit': policy.get('concurrency_limit'),
        'timeout_s': policy.get('timeout_s'),
        'tags': governance.get('tags', ()),
        'trigger': trigger,
    }
    if trigger.get('kind') == 'event':
        deployment['automation'] = {
            'event': source.plan.trigger.event,
            'source': source.plan.trigger.source,
            'run_key': source.plan.trigger.run_key,
        }
    return deployment


def _invoke_prefect_registration_client(client: object, payload: Mapping[str, object]) -> object:
    """Invoke a Prefect registration client while tolerating simple test doubles."""
    for method_name in ('create_deployment', 'apply_deployment', 'register_deployment'):
        method = getattr(client, method_name, None)
        if callable(method):
            return call_sdk(method, payload)
    if callable(client):
        return call_sdk(client, payload)
    raise TypeError('Prefect registration client must expose create/apply/register deployment')


def _dataset_producers(tasks: Tuple[CompiledOrchestrationTask, ...]) -> Mapping[str, str]:
    """Return the step that produces each logical dataset output."""
    producers = {}
    for task in tasks:
        for output_name in task.outputs:
            producers[output_name] = task.name
    return producers


def _submit_prefect_task(task_def: object, args: list, wait_for: list) -> object:
    """Submit or call a Prefect task while tolerating simple stubs."""
    submit = getattr(task_def, 'submit', None)
    if callable(submit):
        try:
            return call_sdk(submit, *args, wait_for=wait_for)
        except TypeError:
            return call_sdk(submit, *args)
    return call_sdk(task_def, *args)


def _timeout_seconds(task: CompiledOrchestrationTask) -> Optional[int]:
    """Return the effective Prefect timeout in seconds."""
    timeout_value = task.timeout_s
    if timeout_value is None:
        timeout_value = optional_int(
            task.provider_policy(PROVIDER_PREFECT).get('timeout_s'),
            field='prefect timeout_s',
        )
    if timeout_value is None:
        return None
    return timeout_value
