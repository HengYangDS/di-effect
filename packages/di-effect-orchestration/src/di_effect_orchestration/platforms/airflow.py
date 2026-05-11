"""Airflow adapter for di-effect orchestration exports.

Responsibility: Adapt canonical orchestration plans into Airflow payloads and DAGs.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Tuple

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.boundaries.sdk import call_sdk
from di_effect_compat.runtime.boundaries.sdk import import_sdk
from di_effect_compat.runtime.boundaries.sdk import optional_int
from di_effect_compat.runtime.boundaries.sdk import optional_sdk_attr
from di_effect_compat.runtime.boundaries.sdk import supported_kwargs
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_orchestration.contracts.adapters import AdapterManifest
from di_effect_orchestration.runtime.compiled.artifacts import CompiledAssetBinding
from di_effect_orchestration.runtime.compiled.plan import CompiledOrchestrationPlan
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
from di_effect_orchestration.runtime.providers.registry import PROVIDER_AIRFLOW

# ============================================================================
# Types and Constants
# ============================================================================

_TaskFactory = Callable[
    [CompiledOrchestrationSource, CompiledOrchestrationTask],
    Mapping[str, object],
]

# ============================================================================
# Public API
# ============================================================================


@attrs.define(slots=True)
class AirflowAdapter:
    """Airflow adapter with deterministic projection outputs."""

    export_format: str = provider_default_export_format(PROVIDER_AIRFLOW)
    task_factory: Optional[_TaskFactory] = None

    def manifest(self) -> AdapterManifest:
        """Return adapter manifest metadata."""
        return provider_manifest(PROVIDER_AIRFLOW)

    def export(
        self,
        source: CompiledOrchestrationSource,
        *,
        export_format: Optional[str] = None,
    ) -> object:
        """Project one compiled orchestration source into Airflow artifacts."""
        if not isinstance(source, CompiledOrchestrationSource):
            raise TypeError(
                'AirflowAdapter.export() requires a CompiledOrchestrationSource; '
                'call compile_orchestration_source() first'
            )
        fmt = resolve_provider_export_format(
            PROVIDER_AIRFLOW,
            export_format,
            configured=self.export_format,
        )
        if fmt == 'dag':
            return _build_airflow_dag(source, task_factory=self.task_factory)
        return build_provider_export_payload(
            source,
            provider=PROVIDER_AIRFLOW,
        )


def build_airflow_projection_bundle(
    source: CompiledOrchestrationSource,
    *,
    task_factory: Optional[_TaskFactory] = None,
    include_dag: bool = True,
) -> OrchestrationProjectionBundle:
    """Return Airflow projections derived from one compiled orchestration source."""
    adapters = {'payload': AirflowAdapter()}
    if include_dag:
        adapters['dag'] = AirflowAdapter(export_format='dag', task_factory=task_factory)
    return build_projection_bundle(source, adapters=adapters)


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_airflow() -> object:
    """Ensure the Airflow optional dependency is available."""
    return require_provider_dependency(PROVIDER_AIRFLOW, feature='airflow', label='airflow')


def _build_airflow_dag(
    source: CompiledOrchestrationSource,
    *,
    task_factory: Optional[_TaskFactory] = None,
) -> object:
    """Build an Airflow DAG from exported pipeline payloads."""
    _ensure_airflow()
    try:
        airflow_python = import_sdk(
            'airflow.providers.standard.operators.python',
            label='Airflow',
        )
        airflow_sdk = import_sdk('airflow.sdk', label='Airflow')
        python_operator_cls = airflow_python.PythonOperator
        dag_cls = airflow_sdk.DAG
        asset_cls = optional_sdk_attr(airflow_sdk, 'Asset')
    except (AttributeError, ImportError) as exc:
        raise DependencyError(f'Airflow import failed: {exc}') from exc

    dag_kwargs = {
        'dag_id': source.plan.name,
        'schedule': _airflow_schedule(source.plan, asset_cls),
        'start_date': datetime(2020, 1, 1, tzinfo=timezone.utc),
        'catchup': False,
        'description': source.plan.description,
    }
    dag = dag_cls(**supported_kwargs(dag_cls, dag_kwargs))

    tasks = {}
    for task in source.plan.ordered_tasks():
        task_kwargs = {}
        if task_factory is not None:
            task_kwargs = dict(task_factory(source, task) or {})
        policy = task.provider_policy(PROVIDER_AIRFLOW)
        if 'pool' in policy:
            task_kwargs.setdefault('pool', policy['pool'])
        if 'pool_slots' in policy:
            task_kwargs.setdefault('pool_slots', policy['pool_slots'])
        inlets = _airflow_assets(asset_cls, task.asset_inputs)
        outlets = _airflow_assets(asset_cls, task.asset_outputs)
        if inlets:
            task_kwargs.setdefault('inlets', inlets)
        if outlets:
            task_kwargs.setdefault('outlets', outlets)
        python_callable = task_kwargs.pop('python_callable', source.callable_for_task(task.name))
        task_operator = python_operator_cls(
            **supported_kwargs(
                python_operator_cls,
                {
                    'task_id': task.name,
                    'python_callable': python_callable,
                    'retries': task.retries,
                    'execution_timeout': _execution_timeout(task),
                    'dag': dag,
                    **task_kwargs,
                },
            )
        )
        tasks[task_operator.task_id] = task_operator

    for upstream, downstream in source.plan.edges:
        tasks[upstream] >> tasks[downstream]

    return dag


def _airflow_assets(
    asset_cls: Optional[object],
    bindings: Tuple[CompiledAssetBinding, ...],
) -> tuple:
    """Return Airflow assets for inlets or outlets when the SDK supports them."""
    if asset_cls is None:
        return ()
    compiled = []
    for binding in bindings:
        compiled.append(call_sdk(asset_cls, binding.name))
    return tuple(compiled)


def _airflow_schedule(
    plan: CompiledOrchestrationPlan,
    asset_cls: Optional[object],
) -> object:
    """Return the Airflow DAG schedule argument."""
    trigger = plan.trigger
    if (
        trigger.kind == 'event'
        and trigger.source == 'dataset'
        and asset_cls is not None
        and trigger.event
    ):
        return [call_sdk(asset_cls, trigger.event)]
    return plan.schedule


def _execution_timeout(task: CompiledOrchestrationTask) -> Optional[timedelta]:
    """Return the effective Airflow execution timeout."""
    timeout_value = task.timeout_s
    if timeout_value is None:
        timeout_value = optional_int(
            task.provider_policy(PROVIDER_AIRFLOW).get('sla_s'),
            field='airflow sla_s',
        )
    if timeout_value is None:
        return None
    return timedelta(seconds=timeout_value)
