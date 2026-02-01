"""Minimal DolphinScheduler adapter for di-effect orchestration exports."""

from typing import Mapping
from typing import Optional

import di_effect_compat.patches as attrs
from di_effect_core.policy import PolicyEngine
from di_effect_data.metadata import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata import MetadataRegistry
from di_effect_data.pipeline import PipelineSpec
from di_effect_data.pipeline import StepSpec
from di_effect_data.runtime import AdapterContext
from di_effect_orchestration.export import base_task_payload
from di_effect_orchestration.export import build_export_payload

__all__ = [
    'DolphinSchedulerAdapter',
]


def _map_dolphinscheduler_policy(metadata: Mapping[str, object]) -> dict:
    mapped = {}
    if 'resource.queue' in metadata:
        mapped['worker_group'] = metadata['resource.queue']
    if 'resource.concurrency' in metadata:
        mapped['max_running'] = metadata['resource.concurrency']
    if 'sla.max_duration_s' in metadata:
        mapped['timeout_s'] = metadata['sla.max_duration_s']
    if 'backfill.max_runs' in metadata and 'resource.concurrency' not in metadata:
        mapped['max_running'] = metadata['backfill.max_runs']
    return mapped


def _build_payload(
    spec: PipelineSpec,
    payload: Mapping[str, object],
    *,
    base_url: str,
    project_code: str,
    token: Optional[str] = None,
) -> Mapping[str, object]:
    endpoint = f"{base_url.rstrip('/')}/projects/{project_code}/process-definition"
    headers = {}
    if token:
        headers['token'] = token
    return {
        'endpoint': endpoint,
        'headers': headers,
        'payload': {
            'name': spec.name,
            'schedule': spec.schedule,
            'edges': payload['edges'],
            'tasks': payload['tasks'],
            'metadata': payload['pipeline_metadata'],
        },
        'pipeline_policy': payload.get('pipeline_policy', {}),
        'context': payload['context'],
        'issues': payload['issues'],
    }


@attrs.define(slots=True)
class DolphinSchedulerAdapter:
    """DolphinScheduler adapter with deterministic export and metadata validation."""

    registry: MetadataRegistry = attrs.field(default=DEFAULT_METADATA_REGISTRY)
    defaults: Mapping[str, object] = attrs.field(factory=dict)
    export_format: str = 'dict'
    base_url: Optional[str] = None
    project_code: Optional[str] = None
    token: Optional[str] = None

    def validate(
        self,
        spec: PipelineSpec,
        *,
        strict: bool = False,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> list:
        return spec.validate(
            registry=self.registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )

    def export(
        self,
        spec: PipelineSpec,
        context: Optional[AdapterContext] = None,
        *,
        strict: bool = False,
        profile: Optional[str] = 'base',
        export_format: Optional[str] = None,
        policy_engine: Optional[PolicyEngine] = None,
    ) -> Mapping[str, object]:
        payload = dict(
            build_export_payload(
                spec,
                context,
                registry=self.registry,
                defaults=self.defaults,
                strict=strict,
                profile=profile,
                policy_engine=policy_engine,
                step_exporter=_export_step,
            )
        )

        pipeline_policy = _map_dolphinscheduler_policy(payload['pipeline_metadata'])
        if pipeline_policy:
            payload['pipeline_policy'] = pipeline_policy

        fmt = export_format or self.export_format
        if fmt == 'payload':
            if not self.base_url or not self.project_code:
                raise ValueError('base_url and project_code are required for payload export')
            return _build_payload(
                spec,
                payload,
                base_url=self.base_url,
                project_code=self.project_code,
                token=self.token,
            )
        if fmt != 'dict':
            raise ValueError('DolphinSchedulerAdapter export_format supports dict or payload outputs')
        return payload


def _export_step(step: StepSpec, metadata: Mapping[str, object]) -> dict:
    payload = base_task_payload(step, metadata)
    payload['policy'] = _map_dolphinscheduler_policy(metadata)
    return payload
