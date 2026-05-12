"""DolphinScheduler adapter for di-effect orchestration exports.

Responsibility: Project compiled orchestration plans into DolphinScheduler payloads.
Usage: Use through AdapterManifest to validate and export compiled orchestration sources.
Boundary: Does not submit or manage DolphinScheduler jobs; only builds payloads.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
from typing import Mapping
from typing import Optional

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.stdlib.shlex import shell_join
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_orchestration.contracts.adapters import AdapterManifest
from di_effect_orchestration.runtime.compiled.plan import CompiledOrchestrationTask
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource
from di_effect_orchestration.runtime.export import build_provider_export_payload
from di_effect_orchestration.runtime.projection_bundle import OrchestrationProjectionBundle
from di_effect_orchestration.runtime.projection_bundle import build_projection_bundle
from di_effect_orchestration.runtime.providers.projection.formats import (
    provider_default_export_format,
)
from di_effect_orchestration.runtime.providers.projection.formats import (
    resolve_provider_export_format,
)
from di_effect_orchestration.runtime.providers.projection.manifests import provider_manifest
from di_effect_orchestration.runtime.providers.registry import PROVIDER_DOLPHINSCHEDULER

# ============================================================================
# Public API
# ============================================================================


@attrs.define(slots=True)
class DolphinSchedulerAdapter:
    """DolphinScheduler adapter with deterministic projection outputs."""

    export_format: str = provider_default_export_format(PROVIDER_DOLPHINSCHEDULER)
    base_url: Optional[str] = None
    project_code: Optional[str] = None
    token: Optional[str] = None

    def manifest(self) -> AdapterManifest:
        """Return the adapter manifest."""
        return provider_manifest(PROVIDER_DOLPHINSCHEDULER)

    def export(
        self,
        source: CompiledOrchestrationSource,
        *,
        export_format: Optional[str] = None,
    ) -> Mapping[str, object]:
        """Project one compiled orchestration source into DolphinScheduler artifacts."""
        if not isinstance(source, CompiledOrchestrationSource):
            raise TypeError(
                'DolphinSchedulerAdapter.export() requires a CompiledOrchestrationSource; '
                'call compile_orchestration_source() first'
            )
        fmt = resolve_provider_export_format(
            PROVIDER_DOLPHINSCHEDULER,
            export_format,
            configured=self.export_format,
        )
        if fmt == 'payload':
            if not self.base_url or not self.project_code:
                raise ValueError('base_url and project_code are required for payload export')
            definition = _build_definition_payload(source)
            return _build_payload(
                source,
                definition,
                base_url=self.base_url,
                project_code=self.project_code,
                token=self.token,
            )
        if fmt == 'definition':
            return _build_definition_payload(source)
        return build_provider_export_payload(
            source,
            provider=PROVIDER_DOLPHINSCHEDULER,
        )


def build_dolphinscheduler_projection_bundle(
    source: CompiledOrchestrationSource,
    *,
    base_url: Optional[str] = None,
    project_code: Optional[str] = None,
    token: Optional[str] = None,
) -> OrchestrationProjectionBundle:
    """Return DolphinScheduler definition and control-plane projections for one source."""
    adapters = {'definition': DolphinSchedulerAdapter(export_format='definition')}
    if base_url and project_code:
        adapters['payload'] = DolphinSchedulerAdapter(
            export_format='payload',
            base_url=base_url,
            project_code=project_code,
            token=token,
        )
    return build_projection_bundle(source, adapters=adapters)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_payload(
    source: CompiledOrchestrationSource,
    definition: Mapping[str, object],
    *,
    base_url: str,
    project_code: str,
    token: Optional[str] = None,
) -> Mapping[str, object]:
    """Build a DolphinScheduler API payload wrapper around the definition payload."""
    plan = source.plan
    provider_payload = build_provider_export_payload(
        source,
        provider=PROVIDER_DOLPHINSCHEDULER,
    )
    endpoint = f'{base_url.rstrip("/")}/projects/{project_code}/process-definition'
    headers = {}
    if token:
        headers['token'] = token
    return {
        'endpoint': endpoint,
        'headers': headers,
        'payload': {
            'name': definition['name'],
            'description': definition.get('description', ''),
            'globalParams': definition['globalParams'],
            'locations': definition['locations'],
            'timeout': definition['timeout'],
            'taskRelationJson': definition['taskRelationJson'],
            'taskDefinitionJson': definition['taskDefinitionJson'],
            'executionType': definition.get('executionType', 'PARALLEL'),
            'edges': plan.edges,
            'tasks': provider_payload['tasks'],
            'schedule': definition.get('schedule'),
        },
        'pipeline_policy': provider_payload.get('pipeline_policy', {}),
        'context': plan.context,
        'issues': plan.issues,
    }


def _stable_code(value: str) -> int:
    """Return a stable numeric code for DolphinScheduler entities."""
    digest = hashlib.sha256(value.encode('utf-8')).hexdigest()[:15]
    return int(digest, 16)


def _task_shell_params(task: CompiledOrchestrationTask) -> Mapping[str, object]:
    """Return DolphinScheduler shell task parameters for a compiled task."""
    return {
        'resourceList': [],
        'localParams': [],
        'rawScript': _task_raw_script(task),
        'dependence': {},
        'conditionResult': {
            'successNode': [''],
            'failedNode': [''],
        },
        'waitStartTimeout': {},
    }


def _task_raw_script(task: CompiledOrchestrationTask) -> str:
    """Return a shell command that executes the compiled task through the canonical runner."""
    command = [
        'di-effect',
        'orchestration',
        'task',
        'invoke',
        '--task',
        task.name,
        '--callable',
        task.callable,
        '--io-kind',
        task.io_kind,
        '--inputs-json',
    ]
    return '{}\n{} "${{DI_EFFECT_ORCHESTRATION_TASK_INPUTS_JSON:-[]}}"'.format(
        'set -eu',
        shell_join(command),
    )


def _build_definition_payload(
    source: CompiledOrchestrationSource,
) -> Mapping[str, object]:
    """Build a DolphinScheduler process-definition payload directly from one compiled source."""
    if not isinstance(source, CompiledOrchestrationSource):
        raise TypeError('source must be a CompiledOrchestrationSource')
    plan = source.plan
    pipeline_metadata = plan.metadata
    pipeline_policy = plan.provider_policy(PROVIDER_DOLPHINSCHEDULER)
    code_map = {}
    task_defs = []
    locations = []
    for idx, task in enumerate(plan.ordered_tasks()):
        code = _stable_code(f'{plan.name}:{task.name}')
        code_map[task.name] = code
        policy = task.provider_policy(PROVIDER_DOLPHINSCHEDULER)
        timeout_value = task.timeout_s or policy.get('timeout_s') or 0
        task_defs.append(
            {
                'code': code,
                'name': task.name,
                'taskType': 'SHELL',
                'taskParams': _task_shell_params(task),
                'description': f'di-effect compiled {task.io_kind} step',
                'flag': 'YES',
                'isCache': 'NO',
                'taskPriority': 'MEDIUM',
                'workerGroup': policy.get(
                    'worker_group', pipeline_policy.get('worker_group', 'default')
                ),
                'failRetryTimes': task.retries,
                'failRetryInterval': 1,
                'timeoutFlag': 'OPEN' if timeout_value else 'CLOSE',
                'timeoutNotifyStrategy': 'WARN' if timeout_value else '',
                'timeout': int_token(timeout_value),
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
    for upstream_step, downstream_step in plan.edges:
        relations.append(
            {
                'name': f'{upstream_step}->{downstream_step}',
                'preTaskCode': code_map[upstream_step],
                'preTaskVersion': 0,
                'postTaskCode': code_map[downstream_step],
                'postTaskVersion': 0,
                'conditionType': 'NONE',
                'conditionParams': {},
            }
        )
    for root in plan.roots:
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
        'name': plan.name,
        'description': plan.description
        or pipeline_metadata.get('description')
        or 'di-effect pipeline',
        'globalParams': json.dumps(
            _global_params(plan.context, plan.run_context), separators=(',', ':')
        ),
        'locations': json.dumps(locations, separators=(',', ':')),
        'taskRelationJson': json.dumps(relations, separators=(',', ':')),
        'taskDefinitionJson': json.dumps(task_defs, separators=(',', ':')),
        'executionType': 'PARALLEL',
        'timeout': int_token(pipeline_policy.get('timeout_s')),
        'metadata': pipeline_metadata,
        'schedule': plan.schedule,
        'trigger': plan.trigger.to_payload(),
        'context': plan.context,
        'issues': plan.issues,
        'pipeline_policy': pipeline_policy,
    }


def _global_params(
    context: Mapping[str, object],
    run_context: Optional[Mapping[str, object]],
) -> list:
    """Return DolphinScheduler global params derived from the compiled plan."""
    params = []
    for mapping in (context, run_context or {}):
        for key, value in mapping.items():
            if value is None or value == ():
                continue
            rendered = json.dumps(value) if isinstance(value, (dict, list, tuple)) else str(value)
            params.append(
                {
                    'prop': key,
                    'direct': 'IN',
                    'type': 'VARCHAR',
                    'value': rendered,
                }
            )
    return params
