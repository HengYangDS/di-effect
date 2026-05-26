"""Chronicle envelope builders.

Responsibility: Build chronicle envelopes for plans, runs, proofs, and transitions.
Usage: Import from runners and event persistence paths that emit chronicle rows.
Boundary: Envelope construction only; no filesystem IO or chronicle selection.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping

from di_effect_contracts.repo.chronicle.rows import chronicle_string_tokens
from di_effect_contracts.repo.events.lease import LEASE_ACQUIRE_EVENT_TYPE
from di_effect_contracts.repo.events.lease import normalize_lease_event_type
from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_rows,
)
from di_effect_contracts.repo.transitions.contract.queries import (
    transition_contract_any_compaction_required,
)
from di_effect_contracts.repo.transitions.contract.queries import transition_contract_value_tokens
from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.repo.chronicle.normalization import extract_transition_inscription_refs
from di_effect_tooling.repo.chronicle.normalization import transition_event_field
from di_effect_tooling.repo.chronicle.reference_compaction import CHRONICLE_REF_PREVIEW_LIMIT
from di_effect_tooling.repo.chronicle.reference_compaction import compact_transition_payload_refs
from di_effect_tooling.runtime.shape import float_value
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

CHRONICLE_TAO_REF = 'system/tao.md'
CHRONICLE_SUCCESS_ESCAPE_DISTANCE = 0
CHRONICLE_FAILURE_ESCAPE_DISTANCE = 3
CHRONICLE_SUCCESS_JUDGMENT = 'success'
TRANSITION_CHRONICLE_INDEX_FIELDS = (
    'agent',
    'task_id',
    'task_branch',
    'title',
    'goal',
    'scope',
    'priority',
    'reason',
    'message',
    'responsible_agent_id',
    *TASK_KERNEL_METADATA_FIELDS,
    'result',
    'evidence_tag',
)

# ============================================================================
# Public API
# ============================================================================


def project_transition_chronicle_event(
    event: dict[str, object],
    *,
    source: str = 'control_plane',
) -> dict[str, object]:
    """Project one transition event into the canonical chronicle envelope."""
    payload_dict = mapping_or_empty(event.get('payload'))
    event_type_token = normalize_lease_event_type(
        str(event.get('type') or payload_dict.get('type') or '').strip()
    )
    if event_type_token:
        payload_dict['type'] = event_type_token
    inscription_refs = extract_transition_inscription_refs(event, payload_dict)
    payload_dict = compact_transition_payload_refs(payload_dict)
    status = str(event.get('status') or payload_dict.get('status') or '').strip()
    if not status and event_type_token == LEASE_ACQUIRE_EVENT_TYPE:
        status = 'now'
    recorded_at = str(
        event.get('ts')
        or event.get('recorded_at_utc')
        or event.get('generated_at_utc')
        or payload_dict.get('ts')
        or ''
    ).strip()
    chronicle: dict[str, object] = {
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
        chronicle['actor'] = mapping_or_empty(actor)

    for field in TRANSITION_CHRONICLE_INDEX_FIELDS:
        value = transition_event_field(event, payload_dict, field)
        if value not in (None, '', [], {}):
            chronicle[field] = value

    if status:
        chronicle['status'] = status

    _attach_bounded_inscription_refs(
        chronicle,
        inscription_refs,
    )

    return chronicle


def project_plan_chronicle_event(
    plan: dict[str, object],
    *,
    source: str,
    tao_ref: str = CHRONICLE_TAO_REF,
) -> dict[str, object]:
    """Project one governance plan into the canonical chronicle envelope."""
    event = _kernel_chronicle_base_event(
        plan,
        source=source,
        entry_kind='plan',
        mode=str(plan.get('mode') or 'observe'),
        tao_ref=tao_ref,
    )
    recorded_at = str(plan.get('generated_at_utc') or utc_now()).strip()
    event['recorded_at_utc'] = recorded_at
    event['generated_at_utc'] = str(plan.get('generated_at_utc') or '').strip()
    event['transitions'] = _plan_transition_rows(plan)
    _attach_bounded_inscription_refs(event, _plan_inscription_refs(plan))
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
    plan: dict[str, object] | None = None,
    inscription_refs: Iterable[str] | None = None,
    detail: str = '',
    tao_ref: str = CHRONICLE_TAO_REF,
) -> dict[str, object]:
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
            'generated_at_utc': utc_now(),
            'status': judgment_token,
            'judgment': judgment_token,
            'reason': str(reason or '').strip(),
            'notes': _compose_chronicle_notes(reason=reason, detail=detail),
            'returned_to_deep': judgment_token != CHRONICLE_SUCCESS_JUDGMENT,
            'escape_distance': _chronicle_escape_distance(judgment_token),
            'path_count': _plan_summary_value(plan, 'path_count') if plan else 0,
            'transition_count': _plan_summary_value(plan, 'transition_count') if plan else 0,
            'subject_count': _plan_summary_value(plan, 'subject_count') if plan else 0,
            'contract_count': _plan_summary_value(plan, 'contract_count') if plan else 0,
            'principle_count': _plan_summary_value(plan, 'principle_count') if plan else 0,
            'proof_set_count': _plan_summary_value(plan, 'proof_set_count') if plan else 0,
            'projection_count': _plan_summary_value(plan, 'projection_count') if plan else 0,
            'construction_set_count': _plan_summary_value(plan, 'construction_set_count')
            if plan
            else 0,
        }
    )
    _attach_bounded_inscription_refs(
        event,
        chronicle_string_tokens(
            inscription_refs if inscription_refs is not None else _plan_inscription_refs(plan)
        ),
    )
    event['stage'] = str(stage or '').strip()
    return event


def project_execution_chronicle_event(
    *,
    runtime: str,
    source: str,
    payload: Mapping[str, object] | None = None,
    result: Mapping[str, object] | None = None,
    runtime_fact: Mapping[str, object] | None = None,
    tao_ref: str = CHRONICLE_TAO_REF,
) -> dict[str, object]:
    """Project one runtime execution fact into the canonical chronicle envelope."""
    payload_mapping = mapping_or_empty(payload)
    result_mapping = mapping_or_empty(result)
    runtime_fact_mapping = mapping_or_empty(runtime_fact)
    nested_runtime_fact = runtime_fact_mapping.get('runtime_fact')
    runtime_fact_payload = mapping_or_empty(nested_runtime_fact)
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
        or utc_now()
    ).strip()
    recorded_at = str(
        result_mapping.get('started_at') or runtime_fact_submitted_at or utc_now()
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
    source_status = str(
        runtime_fact_mapping.get('source_status') or payload_mapping.get('source_status') or ''
    ).strip()
    invocation_trigger = (
        str(
            runtime_fact_mapping.get('invocation_trigger')
            or payload_mapping.get('invocation_trigger')
            or runtime_fact_payload.get('invocation_trigger')
            or ('periodic' if source_status == 'scheduled_execution' else 'manual')
        )
        .strip()
        .lower()
    )
    invocation_reason = (
        str(
            runtime_fact_mapping.get('invocation_reason')
            or payload_mapping.get('invocation_reason')
            or runtime_fact_payload.get('invocation_reason')
            or ''
        )
        .strip()
        .lower()
    )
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
            'source_status': source_status,
            'invocation_trigger': invocation_trigger,
            'invocation_reason': invocation_reason,
            'started_at': str(result_mapping.get('started_at') or '').strip(),
            'finished_at': str(result_mapping.get('finished_at') or '').strip(),
            'exit_code': _execution_int_value(result_mapping.get('exit_code')),
            'timed_out': bool(result_mapping.get('timed_out')),
            'runtime_fact_submitted': bool(runtime_fact_submitted),
            'runtime_fact_submitted_at': runtime_fact_submitted_at,
            'runtime_fact_reason': runtime_fact_reason,
            'workflow_status': workflow_status,
            'returned_to_deep': judgment != CHRONICLE_SUCCESS_JUDGMENT,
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
                'source_status': source_status,
                'invocation_trigger': invocation_trigger,
                'invocation_reason': invocation_reason,
                'runtime_fact': {
                    'submitted': bool(runtime_fact_submitted),
                    'submitted_at': runtime_fact_submitted_at,
                    'reason': runtime_fact_reason,
                    'workflow_status': workflow_status,
                    'invocation_trigger': invocation_trigger,
                    'invocation_reason': invocation_reason,
                },
            },
        }
    )
    elapsed_seconds = result_mapping.get('elapsed_seconds')
    if elapsed_seconds not in (None, ''):
        event['elapsed_seconds'] = _execution_float_value(elapsed_seconds)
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
    plan: dict[str, object] | None = None,
    tao_ref: str = CHRONICLE_TAO_REF,
) -> dict[str, object]:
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
            'generated_at_utc': utc_now(),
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
            if judgment_token != CHRONICLE_SUCCESS_JUDGMENT
            else '',
            'notes': 'reason=proof_command_failed'
            if judgment_token != CHRONICLE_SUCCESS_JUDGMENT
            else '',
            'return_code': int(return_code),
            'returned_to_deep': judgment_token != CHRONICLE_SUCCESS_JUDGMENT,
            'escape_distance': _chronicle_escape_distance(judgment_token),
        }
    )
    return event


# ============================================================================
# Private Helpers
# ============================================================================


def _kernel_chronicle_base_event(
    plan: dict[str, object] | None,
    *,
    source: str,
    entry_kind: str,
    mode: str,
    tao_ref: str,
) -> dict[str, object]:
    transition_rows = _plan_transition_rows(plan)
    kernel_metadata = _plan_task_kernel_metadata(plan)
    contract_ids = _plan_row_ids(plan, 'contracts')
    principle_ids = _plan_row_ids(plan, 'principles')
    proof_set_ids = _plan_row_ids(plan, 'proof_sets')
    projection_ids = _plan_row_ids(plan, 'projections')
    construction_set_ids = _plan_row_ids(plan, 'construction_sets')
    stage = str(plan.get('stage') or '').strip() if isinstance(plan, dict) else ''
    payload = {
        'type': 'kernel.chronicle',
        'entry_kind': str(entry_kind or '').strip(),
        'recorded_at_utc': utc_now(),
        'generated_at_utc': str(plan.get('generated_at_utc') or '').strip()
        if isinstance(plan, dict)
        else '',
        'mode': str(mode or '').strip() or 'observe',
        'stage': stage,
        'source': str(source or '').strip(),
        'tao_ref': str(tao_ref or '').strip() or CHRONICLE_TAO_REF,
        **kernel_metadata,
        'transition_verbs': transition_contract_value_tokens(transition_rows, key='verbs'),
        'contract_ids': contract_ids,
        'principle_ids': principle_ids,
        'proof_set_ids': proof_set_ids,
        'projection_ids': projection_ids,
        'construction_set_ids': construction_set_ids,
        'measure_ids': list(proof_set_ids),
    }
    if isinstance(plan, dict):
        payload['paths'] = _plan_inscription_refs(plan)
    return payload


def _plan_task_kernel_metadata(plan: dict[str, object] | None) -> dict[str, object]:
    transition_rows = _plan_transition_rows(plan)
    return normalize_task_kernel_metadata_snapshot(
        {
            'transition_ids': transition_contract_value_tokens(transition_rows, key='id'),
            'transition_reuse_decisions': transition_contract_value_tokens(
                transition_rows,
                key='reuse_decision',
            ),
            'compaction_required': transition_contract_any_compaction_required(transition_rows),
            'subject_ids': _plan_row_ids(plan, 'subjects'),
        }
    )


def _plan_row_ids(plan: dict[str, object] | None, key: str) -> list[str]:
    if not isinstance(plan, dict):
        return []
    rows = mapping_sequence(plan.get(key))
    values = []
    for item in rows:
        token = str(item.get('id') or '').strip()
        if token:
            values.append(token)
    return values


def _plan_transition_rows(plan: dict[str, object] | None) -> list[dict[str, object]]:
    if not isinstance(plan, dict):
        return []
    return normalize_transition_contract_rows(plan.get('transitions'))


def _plan_inscription_refs(plan: dict[str, object] | None) -> list[str]:
    if not isinstance(plan, dict):
        return []
    return chronicle_string_tokens(plan.get('paths'))


def _attach_bounded_inscription_refs(target: dict[str, object], refs: Iterable[str]) -> None:
    tokens = chronicle_string_tokens(refs)
    if not tokens:
        return
    preview = tokens[:CHRONICLE_REF_PREVIEW_LIMIT]
    target['inscription_refs'] = preview
    target['paths'] = list(preview)
    target['inscription_ref_count'] = len(tokens)
    if len(tokens) > len(preview):
        target['inscription_refs_truncated'] = True
        target['inscription_ref_preview_limit'] = CHRONICLE_REF_PREVIEW_LIMIT


def _plan_summary_value(plan: dict[str, object] | None, key: str) -> int:
    if not isinstance(plan, dict):
        return 0
    summary = mapping_or_empty(plan.get('summary'))
    return _execution_int_value(summary.get(key))


def _compose_chronicle_notes(*, reason: str, detail: str) -> str:
    reason_token = str(reason or '').strip()
    detail_token = str(detail or '').strip()
    if reason_token and detail_token:
        return f'reason={reason_token}; {detail_token}'
    if reason_token:
        return f'reason={reason_token}'
    return detail_token


def _chronicle_escape_distance(judgment: str) -> int:
    if str(judgment or '').strip() == CHRONICLE_SUCCESS_JUDGMENT:
        return CHRONICLE_SUCCESS_ESCAPE_DISTANCE
    return CHRONICLE_FAILURE_ESCAPE_DISTANCE


def _execution_event_id(
    *,
    runtime: str,
    workflow_id: str,
    run_id: str,
    recorded_at: str,
) -> str:
    runtime_token = str(runtime or '').strip()
    workflow_token = str(workflow_id or '').strip()
    run_token = str(run_id or '').strip()
    recorded_token = str(recorded_at or '').strip()
    if run_token:
        return f'{runtime_token}:{workflow_token}:{run_token}'
    if recorded_token:
        return f'{runtime_token}:{workflow_token}:{recorded_token}'
    return f'{runtime_token}:{workflow_token}'


def _execution_int_value(value: object) -> int:
    try:
        return int_value(value, default=0)
    except ValueError:
        return 0


def _execution_float_value(value: object) -> float:
    try:
        return float_value(value)
    except ValueError:
        return 0.0
