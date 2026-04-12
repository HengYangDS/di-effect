"""Chronicle runtime projection helpers."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_contracts.repo.chronicle_rows import chronicle_string_tokens
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_snapshot
<<<<<<< HEAD
from di_effect_tooling.repo._chronicle_runtime_normalization import (
    _extract_transition_inscription_refs,
)
from di_effect_tooling.repo._chronicle_runtime_normalization import _transition_event_field
from di_effect_tooling.repo._chronicle_runtime_shared import _CHRONICLE_SUCCESS_JUDGMENT
from di_effect_tooling.repo._chronicle_runtime_shared import _CLAIM_TRANSITION_TYPE
from di_effect_tooling.repo._chronicle_runtime_shared import _TRANSITION_CHRONICLE_INDEX_FIELDS
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_FAILURE_ESCAPE_DISTANCE
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_SUCCESS_ESCAPE_DISTANCE
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_TAO_REF

# ============================================================================
# Public API
# ============================================================================


def project_transition_chronicle_event(
    event: Dict[str, object],
    *,
    source: str = 'control_plane',
) -> Dict[str, object]:
    """Project one transition event into the canonical chronicle envelope."""
    payload = event.get('payload')
    payload_dict = dict(payload) if isinstance(payload, dict) else {}
    event_type_token = str(event.get('type') or payload_dict.get('type') or '').strip()
    status = str(event.get('status') or payload_dict.get('status') or '').strip()
    if not status and event_type_token == _CLAIM_TRANSITION_TYPE:
        status = 'now'
    recorded_at = str(
        event.get('ts')
        or event.get('recorded_at_utc')
        or event.get('generated_at_utc')
        or payload_dict.get('ts')
        or ''
    ).strip()
    chronicle = {
        'type': 'kernel.chronicle',
        'entry_kind': 'transition',
        'event_type': event_type_token,
        'recorded_at_utc': recorded_at,
        'generated_at_utc': recorded_at,
        'source': str(source or 'control_plane').strip() or 'control_plane',
        'mode': 'transition',
        'judgment': str(event.get('result') or payload_dict.get('result') or 'ok').strip() or 'ok',
        'trace_id': str(event.get('trace_id') or payload_dict.get('trace_id') or '').strip(),
        'event_id': str(event.get('event_id') or payload_dict.get('event_id') or '').strip(),
        'policy_profile': str(
            event.get('policy_profile') or payload_dict.get('policy_profile') or ''
        ).strip(),
        'payload': payload_dict,
    }
    actor = event.get('actor')
    if not isinstance(actor, dict):
        payload_actor = payload_dict.get('actor')
        if isinstance(payload_actor, dict):
            actor = payload_actor
    if isinstance(actor, dict):
        chronicle['actor'] = dict(actor)

    for field in _TRANSITION_CHRONICLE_INDEX_FIELDS:
        value = _transition_event_field(event, payload_dict, field)
        if value not in (None, '', [], {}):
            chronicle[field] = value

    if status:
        chronicle['status'] = status

    inscription_refs = _extract_transition_inscription_refs(event, payload_dict)
    if inscription_refs:
        chronicle['inscription_refs'] = inscription_refs
        chronicle['paths'] = list(inscription_refs)

    return chronicle


def project_plan_chronicle_event(
    plan: Dict[str, object],
    *,
    source: str,
    tao_ref: str = CHRONICLE_TAO_REF,
) -> Dict[str, object]:
    """Project one governance plan into the canonical chronicle envelope."""
    event = _kernel_chronicle_base_event(
        plan,
        source=source,
        entry_kind='plan',
        mode=str(plan.get('mode') or 'observe'),
        tao_ref=tao_ref,
    )
    recorded_at = str(plan.get('generated_at_utc') or _utc_now()).strip()
    event['recorded_at_utc'] = recorded_at
    event['generated_at_utc'] = str(plan.get('generated_at_utc') or '').strip()
    event['transitions'] = list(plan.get('transitions') or [])
    event['inscription_refs'] = _plan_inscription_refs(plan)
    event['judgment'] = 'compiled'
    event['returned_to_deep'] = False
    event['escape_distance'] = CHRONICLE_SUCCESS_ESCAPE_DISTANCE
    event['notes'] = ''
    return event


def project_run_chronicle_event(
    *,
    stage: str,
    source: str,
    mode: str,
    judgment: str,
    reason: str,
    plan: Optional[Dict[str, object]] = None,
    inscription_refs: Optional[Iterable[str]] = None,
    detail: str = '',
    tao_ref: str = CHRONICLE_TAO_REF,
) -> Dict[str, object]:
    """Project one run outcome into the canonical chronicle envelope."""
    event = _kernel_chronicle_base_event(
        plan,
        source=source,
        entry_kind='run',
        mode=mode,
        tao_ref=tao_ref,
    )
    judgment_token = str(judgment or '').strip()
    event.update(
        {
            'generated_at_utc': _utc_now(),
            'status': judgment_token,
            'judgment': judgment_token,
            'reason': str(reason or '').strip(),
            'notes': _compose_chronicle_notes(reason=reason, detail=detail),
            'inscription_refs': chronicle_string_tokens(
                inscription_refs if inscription_refs is not None else _plan_inscription_refs(plan)
            ),
            'returned_to_deep': judgment_token != _CHRONICLE_SUCCESS_JUDGMENT,
            'escape_distance': _chronicle_escape_distance(judgment_token),
            'path_count': _plan_summary_value(plan, 'path_count') if plan else 0,
            'transition_count': _plan_summary_value(plan, 'transition_count') if plan else 0,
            'subject_count': _plan_summary_value(plan, 'subject_count') if plan else 0,
            'claim_count': _plan_summary_value(plan, 'claim_count') if plan else 0,
            'principle_count': _plan_summary_value(plan, 'principle_count') if plan else 0,
            'proof_set_count': _plan_summary_value(plan, 'proof_set_count') if plan else 0,
            'projection_count': _plan_summary_value(plan, 'projection_count') if plan else 0,
            'construction_set_count': _plan_summary_value(plan, 'construction_set_count') if plan else 0,
        }
    )
    event['stage'] = str(stage or '').strip()
    return event


def project_execution_chronicle_event(
    *,
    runtime: str,
    source: str,
    payload: Optional[Mapping[str, object]] = None,
    result: Optional[Mapping[str, object]] = None,
    runtime_fact: Optional[Mapping[str, object]] = None,
    tao_ref: str = CHRONICLE_TAO_REF,
) -> Dict[str, object]:
    """Project one runtime execution fact into the canonical chronicle envelope."""
    payload_mapping = dict(payload or {})
    result_mapping = dict(result or {})
    runtime_fact_mapping = dict(runtime_fact or {})
    nested_runtime_fact = runtime_fact_mapping.get('runtime_fact')
    runtime_fact_payload = (
        dict(nested_runtime_fact) if isinstance(nested_runtime_fact, dict) else {}
    )
    runtime_token = str(runtime or '').strip() or 'runtime'
    stage = str(
        payload_mapping.get('cycle_stage')
        or payload_mapping.get('stage')
        or runtime_fact_mapping.get('cycle_stage')
        or 'runtime'
    ).strip() or 'runtime'
    judgment = str(result_mapping.get('judgment') or result_mapping.get('status') or '').strip()
    if not judgment:
        judgment = 'success'
    reason = str(result_mapping.get('reason') or '').strip()
    command_tokens = chronicle_string_tokens(
        result_mapping.get('command') or payload_mapping.get('command')
    )
    command = ' '.join(command_tokens)
    runtime_fact_submitted_at = str(
        runtime_fact_mapping.get('runtime_fact_submitted_at')
        or runtime_fact_payload.get('submitted_at')
        or result_mapping.get('started_at')
        or result_mapping.get('finished_at')
        or _utc_now()
    ).strip()
    recorded_at = str(
        result_mapping.get('started_at') or runtime_fact_submitted_at or _utc_now()
    ).strip()
    generated_at = str(result_mapping.get('finished_at') or recorded_at).strip()
    job_name = str(
        runtime_fact_mapping.get('job_name') or payload_mapping.get('job_name') or ''
    ).strip()
    schedule_id = str(
        runtime_fact_mapping.get('schedule_id') or payload_mapping.get('schedule_id') or ''
    ).strip()
    workflow_name = str(
        runtime_fact_mapping.get('workflow_name') or payload_mapping.get('workflow_name') or ''
    ).strip()
    workflow_id = str(
        runtime_fact_mapping.get('workflow_id')
        or runtime_fact_payload.get('workflow_id')
        or payload_mapping.get('workflow_id')
        or ''
    ).strip()
    run_id = str(
        runtime_fact_mapping.get('run_id')
        or runtime_fact_payload.get('run_id')
        or payload_mapping.get('run_id')
        or ''
    ).strip()
    namespace = str(
        runtime_fact_mapping.get('namespace') or payload_mapping.get('namespace') or ''
    ).strip()
    task_queue = str(
        runtime_fact_mapping.get('task_queue') or payload_mapping.get('task_queue') or ''
    ).strip()
    runtime_fact_submitted = runtime_fact_mapping.get('runtime_fact_submitted')
    if runtime_fact_submitted in (None, ''):
        runtime_fact_submitted = runtime_fact_payload.get('submitted')
    runtime_fact_reason = str(
        runtime_fact_mapping.get('runtime_fact_reason') or runtime_fact_payload.get('reason') or ''
    ).strip()
    workflow_status = str(
        runtime_fact_mapping.get('workflow_status')
        or runtime_fact_payload.get('workflow_status')
        or ''
    ).strip()
    event = _kernel_chronicle_base_event(
        None,
        source=source,
        entry_kind='run',
        mode='execute',
        tao_ref=tao_ref,
    )
    event.update(
        {
            'runtime': runtime_token,
            'stage': stage,
            'recorded_at_utc': recorded_at,
            'generated_at_utc': generated_at,
            'status': judgment,
            'judgment': judgment,
            'reason': reason,
            'notes': _compose_chronicle_notes(reason=reason, detail=''),
            'job_name': job_name,
            'schedule_id': schedule_id,
            'workflow_name': workflow_name,
            'workflow_id': workflow_id,
            'run_id': run_id,
            'namespace': namespace,
            'task_queue': task_queue,
            'profile': str(payload_mapping.get('profile') or '').strip().lower(),
            'cycle_stage': str(payload_mapping.get('cycle_stage') or '').strip().lower(),
            'verify_mode': str(payload_mapping.get('verify_mode') or '').strip().lower(),
            'cycle_executor_mode': str(payload_mapping.get('cycle_executor_mode') or '')
            .strip()
            .lower(),
            'source_status': str(
                runtime_fact_mapping.get('source_status')
                or payload_mapping.get('source_status')
                or ''
            ).strip(),
            'started_at': str(result_mapping.get('started_at') or '').strip(),
            'finished_at': str(result_mapping.get('finished_at') or '').strip(),
            'exit_code': _execution_int_value(result_mapping.get('exit_code')),
            'timed_out': bool(result_mapping.get('timed_out')),
            'runtime_fact_submitted': bool(runtime_fact_submitted),
            'runtime_fact_submitted_at': runtime_fact_submitted_at,
            'runtime_fact_reason': runtime_fact_reason,
            'workflow_status': workflow_status,
            'returned_to_deep': judgment != _CHRONICLE_SUCCESS_JUDGMENT,
            'escape_distance': _chronicle_escape_distance(judgment),
            'payload': {
                'runtime': runtime_token,
                'command': command_tokens,
                'job_name': job_name,
                'schedule_id': schedule_id,
                'workflow_name': workflow_name,
                'workflow_id': workflow_id,
                'run_id': run_id,
                'namespace': namespace,
                'task_queue': task_queue,
                'profile': str(payload_mapping.get('profile') or '').strip().lower(),
                'cycle_stage': str(payload_mapping.get('cycle_stage') or '').strip().lower(),
                'verify_mode': str(payload_mapping.get('verify_mode') or '').strip().lower(),
                'cycle_executor_mode': str(
                    payload_mapping.get('cycle_executor_mode') or ''
                ).strip().lower(),
||||||| cdf0a5b61
=======

from di_effect_tooling.repo._chronicle_runtime_normalization import (
    _extract_transition_inscription_refs,
)
from di_effect_tooling.repo._chronicle_runtime_normalization import _transition_event_field
from di_effect_tooling.repo._chronicle_runtime_shared import _CHRONICLE_SUCCESS_JUDGMENT
from di_effect_tooling.repo._chronicle_runtime_shared import _CLAIM_TRANSITION_TYPE
from di_effect_tooling.repo._chronicle_runtime_shared import _TRANSITION_CHRONICLE_INDEX_FIELDS
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_FAILURE_ESCAPE_DISTANCE
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_SUCCESS_ESCAPE_DISTANCE
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_TAO_REF

# ============================================================================
# Public API
# ============================================================================


def project_transition_chronicle_event(
    event: Dict[str, object],
    *,
    source: str = 'control_plane',
) -> Dict[str, object]:
    """Project one transition event into the canonical chronicle envelope."""
    payload = event.get('payload')
    payload_dict = dict(payload) if isinstance(payload, dict) else {}
    event_type_token = str(event.get('type') or payload_dict.get('type') or '').strip()
    status = str(event.get('status') or payload_dict.get('status') or '').strip()
    if not status and event_type_token == _CLAIM_TRANSITION_TYPE:
        status = 'now'
    recorded_at = str(
        event.get('ts')
        or event.get('recorded_at_utc')
        or event.get('generated_at_utc')
        or payload_dict.get('ts')
        or ''
    ).strip()
    chronicle = {
        'type': 'kernel.chronicle',
        'entry_kind': 'transition',
        'event_type': event_type_token,
        'recorded_at_utc': recorded_at,
        'generated_at_utc': recorded_at,
        'source': str(source or 'control_plane').strip() or 'control_plane',
        'mode': 'transition',
        'judgment': str(event.get('result') or payload_dict.get('result') or 'ok').strip() or 'ok',
        'trace_id': str(event.get('trace_id') or payload_dict.get('trace_id') or '').strip(),
        'event_id': str(event.get('event_id') or payload_dict.get('event_id') or '').strip(),
        'policy_profile': str(
            event.get('policy_profile') or payload_dict.get('policy_profile') or ''
        ).strip(),
        'payload': payload_dict,
    }
    actor = event.get('actor')
    if not isinstance(actor, dict):
        payload_actor = payload_dict.get('actor')
        if isinstance(payload_actor, dict):
            actor = payload_actor
    if isinstance(actor, dict):
        chronicle['actor'] = dict(actor)

    for field in _TRANSITION_CHRONICLE_INDEX_FIELDS:
        value = _transition_event_field(event, payload_dict, field)
        if value not in (None, '', [], {}):
            chronicle[field] = value

    if status:
        chronicle['status'] = status

    inscription_refs = _extract_transition_inscription_refs(event, payload_dict)
    if inscription_refs:
        chronicle['inscription_refs'] = inscription_refs
        chronicle['paths'] = list(inscription_refs)

    return chronicle


def project_plan_chronicle_event(
    plan: Dict[str, object],
    *,
    source: str,
    tao_ref: str = CHRONICLE_TAO_REF,
) -> Dict[str, object]:
    """Project one governance plan into the canonical chronicle envelope."""
    event = _kernel_chronicle_base_event(
        plan,
        source=source,
        entry_kind='plan',
        mode=str(plan.get('mode') or 'observe'),
        tao_ref=tao_ref,
    )
    recorded_at = str(plan.get('generated_at_utc') or _utc_now()).strip()
    event['recorded_at_utc'] = recorded_at
    event['generated_at_utc'] = str(plan.get('generated_at_utc') or '').strip()
    event['transitions'] = list(plan.get('transitions') or [])
    event['inscription_refs'] = _plan_inscription_refs(plan)
    event['judgment'] = 'compiled'
    event['returned_to_deep'] = False
    event['escape_distance'] = CHRONICLE_SUCCESS_ESCAPE_DISTANCE
    event['notes'] = ''
    return event


def project_run_chronicle_event(
    *,
    stage: str,
    source: str,
    mode: str,
    judgment: str,
    reason: str,
    plan: Optional[Dict[str, object]] = None,
    inscription_refs: Optional[Iterable[str]] = None,
    detail: str = '',
    tao_ref: str = CHRONICLE_TAO_REF,
) -> Dict[str, object]:
    """Project one run outcome into the canonical chronicle envelope."""
    event = _kernel_chronicle_base_event(
        plan,
        source=source,
        entry_kind='run',
        mode=mode,
        tao_ref=tao_ref,
    )
    judgment_token = str(judgment or '').strip()
    event.update(
        {
            'generated_at_utc': _utc_now(),
            'status': judgment_token,
            'judgment': judgment_token,
            'reason': str(reason or '').strip(),
            'notes': _compose_chronicle_notes(reason=reason, detail=detail),
            'inscription_refs': chronicle_string_tokens(
                inscription_refs if inscription_refs is not None else _plan_inscription_refs(plan)
            ),
            'returned_to_deep': judgment_token != _CHRONICLE_SUCCESS_JUDGMENT,
            'escape_distance': _chronicle_escape_distance(judgment_token),
            'path_count': _plan_summary_value(plan, 'path_count') if plan else 0,
            'transition_count': _plan_summary_value(plan, 'transition_count') if plan else 0,
            'subject_count': _plan_summary_value(plan, 'subject_count') if plan else 0,
            'claim_count': _plan_summary_value(plan, 'claim_count') if plan else 0,
            'principle_count': _plan_summary_value(plan, 'principle_count') if plan else 0,
            'proof_set_count': _plan_summary_value(plan, 'proof_set_count') if plan else 0,
            'projection_count': _plan_summary_value(plan, 'projection_count') if plan else 0,
            'construction_set_count': _plan_summary_value(plan, 'construction_set_count')
            if plan
            else 0,
        }
    )
    event['stage'] = str(stage or '').strip()
    return event


def project_execution_chronicle_event(
    *,
    runtime: str,
    source: str,
    payload: Optional[Mapping[str, object]] = None,
    result: Optional[Mapping[str, object]] = None,
    runtime_fact: Optional[Mapping[str, object]] = None,
    tao_ref: str = CHRONICLE_TAO_REF,
) -> Dict[str, object]:
    """Project one runtime execution fact into the canonical chronicle envelope."""
    payload_mapping = dict(payload or {})
    result_mapping = dict(result or {})
    runtime_fact_mapping = dict(runtime_fact or {})
    nested_runtime_fact = runtime_fact_mapping.get('runtime_fact')
    runtime_fact_payload = (
        dict(nested_runtime_fact) if isinstance(nested_runtime_fact, dict) else {}
    )
    runtime_token = str(runtime or '').strip() or 'runtime'
    stage = (
        str(
            payload_mapping.get('cycle_stage')
            or payload_mapping.get('stage')
            or runtime_fact_mapping.get('cycle_stage')
            or 'runtime'
        ).strip()
        or 'runtime'
    )
    judgment = str(result_mapping.get('judgment') or result_mapping.get('status') or '').strip()
    if not judgment:
        judgment = 'success'
    reason = str(result_mapping.get('reason') or '').strip()
    command_tokens = chronicle_string_tokens(
        result_mapping.get('command') or payload_mapping.get('command')
    )
    command = ' '.join(command_tokens)
    runtime_fact_submitted_at = str(
        runtime_fact_mapping.get('runtime_fact_submitted_at')
        or runtime_fact_payload.get('submitted_at')
        or result_mapping.get('started_at')
        or result_mapping.get('finished_at')
        or _utc_now()
    ).strip()
    recorded_at = str(
        result_mapping.get('started_at') or runtime_fact_submitted_at or _utc_now()
    ).strip()
    generated_at = str(result_mapping.get('finished_at') or recorded_at).strip()
    job_name = str(
        runtime_fact_mapping.get('job_name') or payload_mapping.get('job_name') or ''
    ).strip()
    schedule_id = str(
        runtime_fact_mapping.get('schedule_id') or payload_mapping.get('schedule_id') or ''
    ).strip()
    workflow_name = str(
        runtime_fact_mapping.get('workflow_name') or payload_mapping.get('workflow_name') or ''
    ).strip()
    workflow_id = str(
        runtime_fact_mapping.get('workflow_id')
        or runtime_fact_payload.get('workflow_id')
        or payload_mapping.get('workflow_id')
        or ''
    ).strip()
    run_id = str(
        runtime_fact_mapping.get('run_id')
        or runtime_fact_payload.get('run_id')
        or payload_mapping.get('run_id')
        or ''
    ).strip()
    namespace = str(
        runtime_fact_mapping.get('namespace') or payload_mapping.get('namespace') or ''
    ).strip()
    task_queue = str(
        runtime_fact_mapping.get('task_queue') or payload_mapping.get('task_queue') or ''
    ).strip()
    runtime_fact_submitted = runtime_fact_mapping.get('runtime_fact_submitted')
    if runtime_fact_submitted in (None, ''):
        runtime_fact_submitted = runtime_fact_payload.get('submitted')
    runtime_fact_reason = str(
        runtime_fact_mapping.get('runtime_fact_reason') or runtime_fact_payload.get('reason') or ''
    ).strip()
    workflow_status = str(
        runtime_fact_mapping.get('workflow_status')
        or runtime_fact_payload.get('workflow_status')
        or ''
    ).strip()
    event = _kernel_chronicle_base_event(
        None,
        source=source,
        entry_kind='run',
        mode='execute',
        tao_ref=tao_ref,
    )
    event.update(
        {
            'runtime': runtime_token,
            'stage': stage,
            'recorded_at_utc': recorded_at,
            'generated_at_utc': generated_at,
            'status': judgment,
            'judgment': judgment,
            'reason': reason,
            'notes': _compose_chronicle_notes(reason=reason, detail=''),
            'job_name': job_name,
            'schedule_id': schedule_id,
            'workflow_name': workflow_name,
            'workflow_id': workflow_id,
            'run_id': run_id,
            'namespace': namespace,
            'task_queue': task_queue,
            'profile': str(payload_mapping.get('profile') or '').strip().lower(),
            'cycle_stage': str(payload_mapping.get('cycle_stage') or '').strip().lower(),
            'verify_mode': str(payload_mapping.get('verify_mode') or '').strip().lower(),
            'cycle_executor_mode': str(payload_mapping.get('cycle_executor_mode') or '')
            .strip()
            .lower(),
            'source_status': str(
                runtime_fact_mapping.get('source_status')
                or payload_mapping.get('source_status')
                or ''
            ).strip(),
            'started_at': str(result_mapping.get('started_at') or '').strip(),
            'finished_at': str(result_mapping.get('finished_at') or '').strip(),
            'exit_code': _execution_int_value(result_mapping.get('exit_code')),
            'timed_out': bool(result_mapping.get('timed_out')),
            'runtime_fact_submitted': bool(runtime_fact_submitted),
            'runtime_fact_submitted_at': runtime_fact_submitted_at,
            'runtime_fact_reason': runtime_fact_reason,
            'workflow_status': workflow_status,
            'returned_to_deep': judgment != _CHRONICLE_SUCCESS_JUDGMENT,
            'escape_distance': _chronicle_escape_distance(judgment),
            'payload': {
                'runtime': runtime_token,
                'command': command_tokens,
                'job_name': job_name,
                'schedule_id': schedule_id,
                'workflow_name': workflow_name,
                'workflow_id': workflow_id,
                'run_id': run_id,
                'namespace': namespace,
                'task_queue': task_queue,
                'profile': str(payload_mapping.get('profile') or '').strip().lower(),
                'cycle_stage': str(payload_mapping.get('cycle_stage') or '').strip().lower(),
                'verify_mode': str(payload_mapping.get('verify_mode') or '').strip().lower(),
                'cycle_executor_mode': str(payload_mapping.get('cycle_executor_mode') or '')
                .strip()
                .lower(),
>>>>>>> dev
                'runtime_fact': {
                    'submitted': bool(runtime_fact_submitted),
                    'submitted_at': runtime_fact_submitted_at,
                    'reason': runtime_fact_reason,
                    'workflow_status': workflow_status,
                },
            },
        }
    )
    elapsed_seconds = result_mapping.get('elapsed_seconds')
    if elapsed_seconds not in (None, ''):
        event['elapsed_seconds'] = float(elapsed_seconds)
    timeout_seconds = result_mapping.get('activity_timeout_seconds')
    if timeout_seconds not in (None, ''):
        event['activity_timeout_seconds'] = _execution_int_value(timeout_seconds)
    if command:
        event['command'] = command
    if workflow_id:
        event['trace_id'] = workflow_id
        event['event_id'] = _execution_event_id(
            runtime=runtime_token,
            workflow_id=workflow_id,
            run_id=run_id,
            recorded_at=recorded_at,
        )
    return event


def project_proof_chronicle_event(
    *,
    stage: str,
    source: str,
    proof_set_id: str,
    command: str,
    judgment: str,
    return_code: int,
    plan: Optional[Dict[str, object]] = None,
    tao_ref: str = CHRONICLE_TAO_REF,
) -> Dict[str, object]:
    """Project one proof execution outcome into the canonical chronicle envelope."""
    event = _kernel_chronicle_base_event(
        plan,
        source=source,
        entry_kind='proof',
        mode='execute',
        tao_ref=tao_ref,
    )
    judgment_token = str(judgment or '').strip()
    proof_ids = chronicle_string_tokens([proof_set_id])
    command_token = str(command or '').strip()
    event.update(
        {
            'generated_at_utc': _utc_now(),
            'mode': 'execute',
            'stage': str(stage or '').strip(),
            'proof_set_id': str(proof_set_id or '').strip(),
            'proof_set_ids': proof_ids,
            'measure_ids': list(proof_ids),
            'command': command_token,
            'inscription_refs': [command_token] if command_token else [],
            'status': judgment_token,
            'judgment': judgment_token,
            'reason': 'proof_command_failed'
            if judgment_token != _CHRONICLE_SUCCESS_JUDGMENT
            else '',
            'notes': 'reason=proof_command_failed'
            if judgment_token != _CHRONICLE_SUCCESS_JUDGMENT
            else '',
            'return_code': int(return_code),
            'returned_to_deep': judgment_token != _CHRONICLE_SUCCESS_JUDGMENT,
            'escape_distance': _chronicle_escape_distance(judgment_token),
        }
    )
    return event


# ============================================================================
# Private Helpers
# ============================================================================


def _kernel_chronicle_base_event(
    plan: Optional[Dict[str, object]],
    *,
    source: str,
    entry_kind: str,
    mode: str,
    tao_ref: str,
) -> Dict[str, object]:
    """Build one shared kernel.chronicle event skeleton from a governance plan."""
    kernel_metadata = _plan_task_kernel_metadata(plan)
    claim_ids = _plan_row_ids(plan, 'claims')
    principle_ids = _plan_row_ids(plan, 'principles')
    proof_set_ids = _plan_row_ids(plan, 'proof_sets')
    projection_ids = _plan_row_ids(plan, 'projections')
    construction_set_ids = _plan_row_ids(plan, 'construction_sets')
    pivot_ids = _plan_row_ids(plan, 'pivots')
    stage = str(plan.get('stage') or '').strip() if isinstance(plan, dict) else ''
    payload = {
        'type': 'kernel.chronicle',
        'entry_kind': str(entry_kind or '').strip(),
        'recorded_at_utc': _utc_now(),
        'generated_at_utc': str(plan.get('generated_at_utc') or '').strip()
        if isinstance(plan, dict)
        else '',
        'mode': str(mode or '').strip() or 'observe',
        'stage': stage,
        'source': str(source or '').strip(),
        'tao_ref': str(tao_ref or '').strip() or CHRONICLE_TAO_REF,
        **kernel_metadata,
        'transition_verbs': _plan_transition_values(plan, 'verbs'),
        'claim_ids': claim_ids,
        'principle_ids': principle_ids,
        'proof_set_ids': proof_set_ids,
        'projection_ids': projection_ids,
        'construction_set_ids': construction_set_ids,
        'pivot_ids': pivot_ids,
        'measure_ids': list(proof_set_ids),
    }
    if isinstance(plan, dict):
        payload['paths'] = _plan_inscription_refs(plan)
    return payload


def _plan_task_kernel_metadata(plan: Optional[Dict[str, object]]) -> Dict[str, object]:
    """Return normalized kernel metadata derived from one governance plan."""
    return normalize_task_kernel_metadata_snapshot(
        {
            'transition_ids': _plan_row_ids(plan, 'transitions'),
            'transition_reuse_decisions': _plan_transition_values(plan, 'reuse_decision'),
            'compaction_required': _plan_compaction_required(plan),
            'subject_ids': _plan_row_ids(plan, 'subjects'),
        }
    )


def _plan_row_ids(plan: Optional[Dict[str, object]], key: str) -> List[str]:
    """Return ordered ids from one plan row collection."""
    if not isinstance(plan, dict):
        return []
    rows = plan.get(key)
    if not isinstance(rows, list):
        return []
    values = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        token = str(item.get('id') or '').strip()
        if token:
            values.append(token)
    return values


def _plan_transition_values(plan: Optional[Dict[str, object]], key: str) -> List[str]:
    """Return ordered unique values from one transition field across the plan."""
    if not isinstance(plan, dict):
        return []
    rows = plan.get('transitions')
    if not isinstance(rows, list):
        return []
    values = []
    seen = set()
    for item in rows:
        if not isinstance(item, dict):
            continue
        value = item.get(key)
        if isinstance(value, list):
            for raw in value:
                token = str(raw or '').strip()
                if not token or token in seen:
                    continue
                seen.add(token)
                values.append(token)
            continue
        token = str(value or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        values.append(token)
    return values


def _plan_compaction_required(plan: Optional[Dict[str, object]]) -> bool:
    """Return whether any planned transition requires compaction."""
    if not isinstance(plan, dict):
        return False
    rows = plan.get('transitions')
    if not isinstance(rows, list):
        return False
    return any(isinstance(item, dict) and bool(item.get('compaction_required')) for item in rows)


def _plan_inscription_refs(plan: Optional[Dict[str, object]]) -> List[str]:
    """Return normalized plan path refs used by Chronicle rows."""
    if not isinstance(plan, dict):
        return []
    return chronicle_string_tokens(plan.get('paths'))


def _plan_summary_value(plan: Optional[Dict[str, object]], key: str) -> int:
    """Return one integer summary value from a plan payload."""
    if not isinstance(plan, dict):
        return 0
    summary = plan.get('summary', {}) if isinstance(plan.get('summary'), dict) else {}
    try:
        return int(summary.get(key, 0))
    except (TypeError, ValueError):
        return 0


def _compose_chronicle_notes(*, reason: str, detail: str) -> str:
    """Render one compact Chronicle notes field."""
    reason_token = str(reason or '').strip()
    detail_token = str(detail or '').strip()
    if reason_token and detail_token:
        return 'reason={0}; {1}'.format(reason_token, detail_token)
    if reason_token:
        return 'reason={0}'.format(reason_token)
    return detail_token


def _chronicle_escape_distance(judgment: str) -> int:
    """Return escape distance for one Chronicle judgment token."""
    if str(judgment or '').strip() == _CHRONICLE_SUCCESS_JUDGMENT:
        return CHRONICLE_SUCCESS_ESCAPE_DISTANCE
    return CHRONICLE_FAILURE_ESCAPE_DISTANCE


def _execution_event_id(
    *,
    runtime: str,
    workflow_id: str,
    run_id: str,
    recorded_at: str,
) -> str:
    """Build a stable execution event id from runtime identifiers."""
    runtime_token = str(runtime or '').strip()
    workflow_token = str(workflow_id or '').strip()
    run_token = str(run_id or '').strip()
    recorded_token = str(recorded_at or '').strip()
    if run_token:
        return '{0}:{1}:{2}'.format(runtime_token, workflow_token, run_token)
    if recorded_token:
        return '{0}:{1}:{2}'.format(runtime_token, workflow_token, recorded_token)
    return '{0}:{1}'.format(runtime_token, workflow_token)


def _execution_int_value(value: object) -> int:
    """Return one int-like execution field with a zero fallback."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _utc_now() -> str:
    """Return current UTC timestamp in canonical ISO-8601 form."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')
