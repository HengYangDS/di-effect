"""Temporal schedule payload rendering helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import cast

from di_effect_orchestration.workers.temporal.execution import normalize_command
from di_effect_orchestration.workers.temporal.naming import normalize_job_name
from di_effect_orchestration.workers.temporal.scheduling.payloads.plan import SchedulePayloadPlan
from di_effect_orchestration.workers.temporal.scheduling.triggers import build_invocation_context
from di_effect_orchestration.workers.temporal.scheduling.triggers import resolve_job_trigger_policy

# ============================================================================
# Public API
# ============================================================================


def build_schedule_memo(*, plan: SchedulePayloadPlan) -> Dict[str, Any]:
    """Build schedule memo metadata for workflow visibility."""
    normalized_command = normalize_command(plan.command)
    command_preview = ' '.join(normalized_command[:6])
    normalized_job_name = normalize_job_name(plan.identity.job_name)
    resolved_trigger_policy = _resolve_trigger_policy(
        normalized_job_name=normalized_job_name,
        trigger_policy=plan.trigger_policy,
    )
    resolved_invocation_context = _resolve_invocation_context(
        plan=plan,
        resolved_trigger_policy=resolved_trigger_policy,
    )
    return {
        'managed_by': 'repo.temporal.schedules',
        'job_name': normalized_job_name,
        'schedule_id': str(plan.identity.schedule_id).strip(),
        'workflow_id': str(plan.identity.workflow_id).strip(),
        'workflow_name': str(plan.identity.workflow_name).strip(),
        'namespace': str(plan.route.namespace).strip(),
        'task_queue': str(plan.route.task_queue).strip(),
        'profile': str(plan.route.profile).strip().lower(),
        'cycle_stage': str(plan.route.cycle_stage).strip().lower(),
        'verify_mode': str(plan.route.verify_mode).strip().lower(),
        'cycle_executor_mode': str(plan.route.cycle_executor_mode).strip().lower(),
        'interval_minutes': max(1, int(plan.cadence.every_minutes)),
        'overlap_policy': str(plan.cadence.overlap_policy).strip().lower(),
        'invocation_trigger': resolved_invocation_context['invocation_trigger'],
        'invocation_reason': resolved_invocation_context['invocation_reason'],
        'activity_timeout_seconds': int(plan.timeouts.activity_timeout_seconds),
        'workflow_execution_timeout_seconds': int(plan.timeouts.workflow_execution_timeout_seconds),
        'run_timeout_seconds': int(plan.timeouts.run_timeout_seconds),
        'task_timeout_seconds': int(plan.timeouts.task_timeout_seconds),
        'job_metadata': {str(key): value for key, value in plan.job_metadata.items()},
        'trigger_policy': resolved_trigger_policy,
        'command_preview': command_preview,
        'temporal_contract': {
            'activity_name': str(
                plan.temporal_contract.get('activity_name') or 'di-effect.run_shell_command'
            ),
            'retry': (
                dict(cast(Mapping[str, object], plan.temporal_contract.get('retry')))
                if isinstance(plan.temporal_contract.get('retry'), Mapping)
                else {}
            ),
        },
    }


def build_static_summary(*, plan: SchedulePayloadPlan) -> str:
    """Build static workflow summary for Temporal UI."""
    job_metadata = dict(plan.job_metadata or {})
    lane = str(job_metadata.get('lane') or 'general').strip().lower() or 'general'
    purpose = str(job_metadata.get('purpose') or '').strip()
    job_name = normalize_job_name(plan.identity.job_name)
    every_minutes = max(1, int(plan.cadence.every_minutes))
    if purpose:
        return f'[{lane}] {job_name} every {every_minutes}m - {purpose}'
    return f'[{lane}] {job_name} every {every_minutes}m'


def build_static_details(*, plan: SchedulePayloadPlan) -> str:
    """Build static workflow details for Temporal UI."""
    job_metadata = dict(plan.job_metadata or {})
    lane = str(job_metadata.get('lane') or 'general').strip().lower() or 'general'
    domain = str(job_metadata.get('domain') or '').strip().lower()
    purpose = str(job_metadata.get('purpose') or '').strip()
    normalized_job_name = normalize_job_name(plan.identity.job_name)
    resolved_trigger_policy = _resolve_trigger_policy(
        normalized_job_name=normalized_job_name,
        trigger_policy=plan.trigger_policy,
    )
    resolved_invocation_context = _resolve_invocation_context(
        plan=plan,
        resolved_trigger_policy=resolved_trigger_policy,
    )
    overlap_policy_token = str(plan.cadence.overlap_policy).strip().lower()
    fields = [
        f'job={normalized_job_name}',
        f'lane={lane}',
        f'domain={domain or "unknown"}',
        f'schedule_id={plan.identity.schedule_id}',
        f'workflow_name={plan.identity.workflow_name}',
        f'namespace={plan.route.namespace}',
        f'task_queue={plan.route.task_queue}',
        f'cadence_minutes={max(1, int(plan.cadence.every_minutes))}',
        f'activity_timeout_seconds={plan.timeouts.activity_timeout_seconds}',
        f'workflow_execution_timeout_seconds={plan.timeouts.workflow_execution_timeout_seconds}',
        f'run_timeout_seconds={plan.timeouts.run_timeout_seconds}',
        f'task_timeout_seconds={plan.timeouts.task_timeout_seconds}',
        f'overlap_policy={overlap_policy_token}',
        f'primary_trigger={resolved_trigger_policy["primary_trigger"]}',
        f'periodic_role={resolved_trigger_policy["periodic_role"]}',
        f'invocation_trigger={resolved_invocation_context["invocation_trigger"]}',
        f'invocation_reason={resolved_invocation_context["invocation_reason"]}',
    ]
    if purpose:
        fields.append(f'purpose={purpose}')
    fields.append(f'periodic_justification={resolved_trigger_policy["periodic_justification"]}')
    return '; '.join(fields)


def build_schedule_payload(*, plan: SchedulePayloadPlan) -> Dict[str, object]:
    """Build the canonical static schedule payload."""
    normalized_job = normalize_job_name(plan.identity.job_name)
    normalized_command = normalize_command(plan.command)
    resolved_trigger_policy = _resolve_trigger_policy(
        normalized_job_name=normalized_job,
        trigger_policy=plan.trigger_policy,
    )
    resolved_invocation_context = _resolve_invocation_context(
        plan=plan,
        resolved_trigger_policy=resolved_trigger_policy,
    )
    return {
        'job_name': normalized_job,
        'schedule_id': str(plan.identity.schedule_id).strip(),
        'workflow_name': str(plan.identity.workflow_name).strip(),
        'workflow_id': str(plan.identity.workflow_id).strip(),
        'namespace': str(plan.route.namespace).strip(),
        'task_queue': str(plan.route.task_queue).strip(),
        'interval_minutes': max(1, int(plan.cadence.every_minutes)),
        'overlap_policy': str(plan.cadence.overlap_policy).strip().lower(),
        'profile': str(plan.route.profile).strip().lower(),
        'cycle_stage': str(plan.route.cycle_stage).strip().lower(),
        'verify_mode': str(plan.route.verify_mode).strip().lower(),
        'cycle_executor_mode': str(plan.route.cycle_executor_mode).strip().lower(),
        'job_metadata': dict(plan.job_metadata or {}),
        'trigger_policy': resolved_trigger_policy,
        'invocation_trigger': resolved_invocation_context['invocation_trigger'],
        'invocation_reason': resolved_invocation_context['invocation_reason'],
        'command': normalized_command,
        'source_command': list(normalized_command),
        'source_status': 'scheduled_execution',
        'activity_timeout_seconds': max(1, int(plan.timeouts.activity_timeout_seconds)),
        'workflow_execution_timeout_seconds': max(
            1,
            int(plan.timeouts.workflow_execution_timeout_seconds),
        ),
        'run_timeout_seconds': max(1, int(plan.timeouts.run_timeout_seconds)),
        'task_timeout_seconds': max(1, int(plan.timeouts.task_timeout_seconds)),
        'temporal_contract': dict(plan.temporal_contract or {}),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_trigger_policy(
    *,
    normalized_job_name: str,
    trigger_policy: Mapping[str, object],
) -> Dict[str, object]:
    """Resolve one schedule trigger policy against its normalized job name."""
    return resolve_job_trigger_policy(
        job_name=normalized_job_name,
        default_policies={normalized_job_name: trigger_policy},
    )


def _resolve_invocation_context(
    *,
    plan: SchedulePayloadPlan,
    resolved_trigger_policy: Mapping[str, object],
) -> Dict[str, str]:
    """Resolve the concrete invocation context for one rendered schedule plan."""
    invocation_mapping = dict(plan.invocation_context or {})
    invocation_trigger = str(invocation_mapping.get('invocation_trigger') or '').strip()
    if not invocation_trigger:
        invocation_trigger = _default_invocation_trigger(resolved_trigger_policy)
    invocation_reason = str(invocation_mapping.get('invocation_reason') or '').strip()
    if not invocation_reason and invocation_trigger == 'periodic':
        invocation_reason = str(resolved_trigger_policy.get('periodic_justification') or '').strip()
    return build_invocation_context(
        invocation_trigger=invocation_trigger,
        invocation_reason=invocation_reason,
    )


def _default_invocation_trigger(resolved_trigger_policy: Mapping[str, object]) -> str:
    """Derive a concrete invocation trigger from one resolved schedule trigger policy."""
    if bool(resolved_trigger_policy.get('supports_periodic_schedule')):
        return 'periodic'
    primary_trigger = str(resolved_trigger_policy.get('primary_trigger') or '').strip().lower()
    if primary_trigger in {'event', 'manual', 'periodic'}:
        return primary_trigger
    return 'manual'
