"""Minimal DolphinScheduler adapter for di-effect orchestration exports.

Responsibility: Provide an export adapter that maps pipeline specs to DolphinScheduler payloads.
Usage: Use through AdapterManifest to validate and export pipeline specs.
Boundary: Does not submit or manage DolphinScheduler jobs; only builds payloads.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
from typing import Mapping
from typing import Optional
from typing import cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.runtime import AdapterContext
from di_effect_orchestration.adapters import ADAPTER_KIND_ORCHESTRATION
from di_effect_orchestration.adapters import CAP_EXPORT
from di_effect_orchestration.adapters import CAP_EXPORT_FORMAT_DEFINITION
from di_effect_orchestration.adapters import CAP_EXPORT_FORMAT_PAYLOAD
from di_effect_orchestration.adapters import CAP_POLICY_MAPPING
from di_effect_orchestration.adapters import CAP_RUNTIME_CONTEXT
from di_effect_orchestration.adapters import CAP_VALIDATE
from di_effect_orchestration.adapters import AdapterManifest
from di_effect_orchestration.export import base_task_payload
from di_effect_orchestration.export import build_export_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DolphinSchedulerAdapter',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.define(slots=True)
class DolphinSchedulerAdapter:
    """DolphinScheduler adapter with deterministic export and metadata validation.

    Attributes:
        registry (MetadataRegistry): Metadata registry for pipeline validation.
        defaults (Mapping[str, object]): Default metadata values for exports.
        export_format (str): Default export format (dict, payload, definition).
        base_url (Optional[str]): DolphinScheduler base URL for payload exports.
        project_code (Optional[str]): DolphinScheduler project code for payload exports.
        token (Optional[str]): Optional DolphinScheduler token for payload exports.
    """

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
        strict: bool = True,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> list:
        """Validate a pipeline spec against metadata policies.

        Args:
            spec (PipelineSpec): Pipeline spec to validate.
            strict (bool): Whether to treat warnings as errors.
            profile (Optional[str]): Validation profile name.
            policy_engine (Optional[PolicyEngine]): Optional policy engine override.

        Returns:
            list: Validation issues.
        """
        return spec.validate(
            registry=self.registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )

    def manifest(self) -> AdapterManifest:
        """Return the adapter manifest.

        Returns:
            AdapterManifest: Adapter manifest describing export capabilities.
        """
        return AdapterManifest(
            name='dolphinscheduler',
            adapter_type=ADAPTER_KIND_ORCHESTRATION,
            export_formats=('dict', 'payload', 'definition'),
            capabilities=(
                CAP_EXPORT,
                CAP_VALIDATE,
                CAP_POLICY_MAPPING,
                CAP_RUNTIME_CONTEXT,
                CAP_EXPORT_FORMAT_PAYLOAD,
                CAP_EXPORT_FORMAT_DEFINITION,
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
    ) -> Mapping[str, object]:
        """Export a pipeline spec to the configured DolphinScheduler payload format.

        Args:
            spec (PipelineSpec): Pipeline spec to export.
            context (Optional[AdapterContext]): Optional adapter context payload.
            strict (bool): Whether to enforce strict validation.
            profile (Optional[str]): Validation profile name.
            export_format (Optional[str]): Optional format override.
            policy_engine (Optional[PolicyEngine]): Optional policy engine override.

        Returns:
            Mapping[str, object]: Export payload mapping.

        Raises:
            ValueError: When required export settings are missing.
        """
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

        pipeline_metadata = cast(Mapping[str, object], payload['pipeline_metadata'])
        pipeline_policy = _map_dolphinscheduler_policy(pipeline_metadata)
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
        if fmt == 'definition':
            return _build_definition_payload(spec, payload)
        if fmt != 'dict':
            raise ValueError(
                'DolphinSchedulerAdapter export_format supports dict, payload, '
                'or definition outputs'
            )
        return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _map_dolphinscheduler_policy(metadata: Mapping[str, object]) -> dict:
    """Map metadata into DolphinScheduler policy fields.

    Args:
        metadata (Mapping[str, object]): Pipeline or step metadata payload.

    Returns:
        dict: DolphinScheduler policy mapping derived from the metadata.
    """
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
    """Build a DolphinScheduler API payload export wrapper.

    Args:
        spec (PipelineSpec): Pipeline specification to export.
        payload (Mapping[str, object]): Base export payload.
        base_url (str): DolphinScheduler base URL.
        project_code (str): DolphinScheduler project code.
        token (Optional[str]): Optional authentication token.

    Returns:
        Mapping[str, object]: DolphinScheduler API payload wrapper.
    """
    endpoint = f'{base_url.rstrip("/")}/projects/{project_code}/process-definition'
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


def _stable_code(value: str) -> int:
    """Return a stable numeric code for DolphinScheduler entities.

    Args:
        value (str): Input string to hash.

    Returns:
        int: Stable numeric code derived from the input.
    """
    digest = hashlib.sha256(value.encode('utf-8')).hexdigest()[:15]
    return int(digest, 16)


def _task_shell_params(step_name: str) -> dict:
    """Return DolphinScheduler shell task parameters for a step.

    Args:
        step_name (str): Step name to embed in the shell script.

    Returns:
        dict: DolphinScheduler shell task parameters.
    """
    return {
        'resourceList': [],
        'localParams': [],
        'rawScript': "echo '[di-effect] step: {}'".format(step_name),
        'dependence': {},
        'conditionResult': {
            'successNode': [''],
            'failedNode': [''],
        },
        'waitStartTimeout': {},
    }


def _build_definition_payload(
    spec: PipelineSpec,
    payload: Mapping[str, object],
) -> Mapping[str, object]:
    """Build a DolphinScheduler process-definition payload.

    Args:
        spec (PipelineSpec): Pipeline specification to export.
        payload (Mapping[str, object]): Base export payload.

    Returns:
        Mapping[str, object]: DolphinScheduler process-definition payload.
    """
    pipeline_metadata = cast(Mapping[str, object], payload.get('pipeline_metadata', {}))
    pipeline_policy = cast(Mapping[str, object], payload.get('pipeline_policy', {}))
    steps = spec.ordered_steps()
    code_map = {}
    task_defs = []
    locations = []
    edges = spec.deterministic_edges()
    downstream_nodes = {edge[1] for edge in edges}
    roots = [step.name for step in steps if step.name not in downstream_nodes]
    for idx, step in enumerate(steps):
        code = _stable_code('{}:{}'.format(spec.name, step.name))
        code_map[step.name] = code
        task_defs.append(
            {
                'code': code,
                'name': step.name,
                'taskType': 'SHELL',
                'taskParams': _task_shell_params(step.name),
                'description': 'di-effect compiled step',
                'flag': 'YES',
                'isCache': 'NO',
                'taskPriority': 'MEDIUM',
                'workerGroup': pipeline_policy.get('worker_group', 'default'),
                'failRetryTimes': int(step.retries),
                'failRetryInterval': 1,
                'timeoutFlag': 'OPEN' if step.timeout_s else 'CLOSE',
                'timeoutNotifyStrategy': 'WARN' if step.timeout_s else '',
                'timeout': int(step.timeout_s or 0),
                'delayTime': 0,
                'taskGroupId': 0,
                'taskGroupPriority': 0,
                'cpuQuota': -1,
                'memoryMax': -1,
                'environmentCode': -1,
                'taskExecuteType': 'BATCH',
            }
        )
        locations.append(
            {
                'taskCode': code,
                'x': 160 * idx,
                'y': 80,
            }
        )

    relations = []
    for upstream_step, downstream_step in edges:
        relations.append(
            {
                'name': '{}->{}'.format(upstream_step, downstream_step),
                'preTaskCode': code_map[upstream_step],
                'preTaskVersion': 0,
                'postTaskCode': code_map[downstream_step],
                'postTaskVersion': 0,
                'conditionType': 'NONE',
                'conditionParams': {},
            }
        )
    for root in roots:
        relations.append(
            {
                'name': '',
                'preTaskCode': 0,
                'preTaskVersion': 0,
                'postTaskCode': code_map[root],
                'postTaskVersion': 0,
                'conditionType': 'NONE',
                'conditionParams': {},
            }
        )

    return {
        'name': spec.name,
        'description': pipeline_metadata.get('description') or 'di-effect pipeline',
        'globalParams': '[]',
        'locations': json.dumps(locations, separators=(',', ':')),
        'taskRelationJson': json.dumps(relations, separators=(',', ':')),
        'taskDefinitionJson': json.dumps(task_defs, separators=(',', ':')),
        'executionType': 'PARALLEL',
        'timeout': 0,
        'metadata': pipeline_metadata,
        'context': payload['context'],
        'issues': payload['issues'],
        'pipeline_policy': pipeline_policy,
    }


def _export_step(step: StepSpec, metadata: Mapping[str, object]) -> dict:
    """Build an exported DolphinScheduler step payload.

    Args:
        step (StepSpec): Pipeline step specification.
        metadata (Mapping[str, object]): Resolved step metadata payload.

    Returns:
        dict: Exported DolphinScheduler step payload.
    """
    payload = base_task_payload(step, metadata)
    payload['policy'] = _map_dolphinscheduler_policy(metadata)
    return payload
