"""Minimal Airflow adapter for di-effect orchestration exports.

Responsibility: Adapt minimal Airflow adapter for di-effect orchestration exports.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional

from di_effect_compat import attrs
from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.optional.core import require_optional
from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.runtime import AdapterContext
from di_effect_orchestration.adapters import ADAPTER_KIND_ORCHESTRATION
from di_effect_orchestration.adapters import CAP_EXPORT
from di_effect_orchestration.adapters import CAP_EXPORT_FORMAT_DAG
from di_effect_orchestration.adapters import CAP_POLICY_MAPPING
from di_effect_orchestration.adapters import CAP_RUNTIME_CONTEXT
from di_effect_orchestration.adapters import CAP_VALIDATE
from di_effect_orchestration.adapters import AdapterManifest
from di_effect_orchestration.export import base_task_payload
from di_effect_orchestration.export import build_export_payload
from di_effect_orchestration.optional import _AIRFLOW

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AirflowAdapter',
]

# ============================================================================
# Types and Constants
# ============================================================================

TaskFactory = Callable[[PipelineSpec, StepSpec, Mapping[str, object]], Mapping[str, object]]

# ============================================================================
# Public API
# ============================================================================


@attrs.define(slots=True)
class AirflowAdapter:
    """Airflow adapter with deterministic export and metadata validation."""

    registry: MetadataRegistry = attrs.field(default=DEFAULT_METADATA_REGISTRY)
    defaults: Mapping[str, object] = attrs.field(factory=dict)
    export_format: str = 'dict'
    task_factory: Optional[TaskFactory] = None

    def validate(
        self,
        spec: PipelineSpec,
        *,
        strict: bool = True,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> list:
        """Validate a pipeline spec for Airflow export.

        Args:
            spec: Pipeline specification.
            strict: Whether to treat warnings as errors.
            profile: Optional metadata profile name.
            policy_engine: Optional policy engine override.

        Returns:
            List of validation issues.
        """
        return spec.validate(
            registry=self.registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )

    def manifest(self) -> AdapterManifest:
        """Return adapter manifest metadata."""
        return AdapterManifest(
            name='airflow',
            adapter_type=ADAPTER_KIND_ORCHESTRATION,
            export_formats=('dict', 'dag'),
            capabilities=(
                CAP_EXPORT,
                CAP_VALIDATE,
                CAP_POLICY_MAPPING,
                CAP_RUNTIME_CONTEXT,
                CAP_EXPORT_FORMAT_DAG,
            ),
        )

    def export(
        self,
        spec: PipelineSpec,
        context: Optional[AdapterContext] = None,
        *,
        strict: bool = True,
        profile: Optional[str] = 'base',
        export_format: Optional[str] = None,
        policy_engine: Optional[PolicyEngine] = None,
    ) -> object:
        """Export a pipeline spec into Airflow artifacts.

        Args:
            spec: Pipeline specification.
            context: Optional adapter context.
            strict: Whether to treat warnings as errors.
            profile: Optional metadata profile name.
            export_format: Export format override.
            policy_engine: Optional policy engine override.

        Returns:
            object: Mapping payload or Airflow DAG, depending on export_format.

        Raises:
            ValueError: If an unsupported export format is requested.
        """
        payload = build_export_payload(
            spec,
            context,
            registry=self.registry,
            defaults=self.defaults,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
            step_exporter=_export_step,
        )

        fmt = export_format or self.export_format
        if fmt == 'dag':
            return _build_airflow_dag(spec, payload, task_factory=self.task_factory)
        if fmt != 'dict':
            raise ValueError('AirflowAdapter export_format supports dict or dag outputs')
        return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _map_airflow_policy(metadata: Mapping[str, object]) -> dict:
    """Map airflow policy."""
    mapped = {}
    if 'resource.queue' in metadata:
        mapped['pool'] = metadata['resource.queue']
    if 'resource.concurrency' in metadata:
        mapped['pool_slots'] = metadata['resource.concurrency']
    if 'sla.max_duration_s' in metadata:
        mapped['sla_s'] = metadata['sla.max_duration_s']
    if 'resource.cpu' in metadata:
        mapped['cpu'] = metadata['resource.cpu']
    if 'resource.memory_mb' in metadata:
        mapped['memory_mb'] = metadata['resource.memory_mb']
    return mapped


def _ensure_airflow() -> Any:
    """Ensure airflow."""
    return require_optional(_AIRFLOW, feature='airflow', label='airflow')


def _export_step(step: StepSpec, metadata: Mapping[str, object]) -> dict:
    """Return export step."""
    payload = base_task_payload(step, metadata)
    payload['policy'] = _map_airflow_policy(metadata)
    return payload


def _build_airflow_dag(
    spec: PipelineSpec,
    export_payload: Mapping[str, object],
    *,
    task_factory: Optional[TaskFactory] = None,
) -> Any:
    """Build airflow dag."""
    _ = export_payload
    _ensure_airflow()
    try:
        from airflow.providers.standard.operators.python import PythonOperator
        from airflow.sdk import DAG
    except ImportError as exc:
        raise DependencyError(f'Airflow import failed: {exc}') from exc

    dag = DAG(
        dag_id=spec.name,
        schedule=spec.schedule,
        start_date=datetime(2020, 1, 1, tzinfo=timezone.utc),
        catchup=False,
    )

    tasks = {}
    for step in spec.ordered_steps():
        task_kwargs = {}
        if task_factory is not None:
            task_kwargs = dict(task_factory(spec, step, export_payload) or {})
        python_callable = task_kwargs.pop('python_callable', step.fn)
        task = PythonOperator(
            task_id=step.name,
            python_callable=python_callable,
            retries=step.retries,
            execution_timeout=(timedelta(seconds=step.timeout_s) if step.timeout_s else None),
            dag=dag,
            **task_kwargs,
        )
        tasks[step.name] = task

    for upstream, downstream in spec.deterministic_edges():
        tasks[upstream] >> tasks[downstream]

    return dag
