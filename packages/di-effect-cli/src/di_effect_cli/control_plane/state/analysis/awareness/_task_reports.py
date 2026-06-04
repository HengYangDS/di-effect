"""Coordination-awareness task-report builders.

Responsibility: project task, lease, coordination, and event state into awareness task reports.
Usage: import from the public awareness surface while assembling one awareness snapshot.
Boundary: pure task-report analysis only; no IO or mutation side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.core.identity import normalize_task_ids
from di_effect_cli.control_plane.payload.coercion import object_list
from di_effect_cli.control_plane.state.analysis.closeout.plan import (
    resolve_task_closeout_plan_sources,
)
from di_effect_cli.control_plane.state.analysis.execution.continuity import (
    resolve_task_continuity_snapshot,
)
from di_effect_cli.control_plane.state.analysis.task.completion_claims import (
    completion_claims_from_closeout_plan,
)
from di_effect_cli.control_plane.state.analysis.task.completion_claims import (
    resolve_completion_claim_context,
)
from di_effect_contracts.repo.events.rows import event_task_id
from di_effect_contracts.repo.events.rows import event_text
from di_effect_contracts.repo.events.rows import event_type
from di_effect_contracts.repo.events.rows import event_value
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_core.normalize.tokens.sequences.text import text_tokens

from ._events import _event_agent_id
from ._events import _event_summary
from .primitives import _heartbeat_scope_snapshot
from .primitives import _sorted_reasons
from .primitives import _sorted_valid_tokens
from .primitives import _task_responsible_agent_id
from .primitives import _valid_tokens

# ============================================================================
# Private Helpers
# ============================================================================


def _blocked_dependency_task_ids(
    task: Mapping[str, Any],
    tasks: dict[str, dict[str, Any]],
) -> list[str]:
    blocked: list[str] = []
    for dependency_id in normalize_task_ids(task.get('depends_on_task_ids')):
        dependency_task = tasks.get(dependency_id) or {}
        status = str(dependency_task.get('status') or 'missing').strip() or 'missing'
        if status == 'done':
            continue
        blocked.append(dependency_id)
    return blocked


def _build_task_reports(
    tasks: dict[str, dict[str, Any]],
    leases: dict[str, dict[str, Any]],
    coordination: dict[str, Any],
    events: list[dict[str, Any]],
    heartbeats: list[dict[str, Any]],
    *,
    paths: object | None = None,
    task_executions: dict[str, dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    reports = _seed_task_reports(
        tasks,
        leases,
        coordination_tasks=_coordination_tasks(coordination),
        execution_map=_task_execution_map(task_executions),
        paths=paths,
    )
    _link_task_relations(reports)
    _link_common_values(reports, field='context_refs', reason='context')
    _link_common_values(reports, field='subject_ids', reason='subject')
    _link_note_relations(reports, events)
    _attach_last_activity(reports, events)
    _attach_heartbeat_scope(reports, heartbeats)
    _finalize_task_reports(reports)
    return reports


def _coordination_tasks(coordination: dict[str, Any]) -> dict[str, dict[str, Any]]:
    tasks = coordination.get('tasks') if isinstance(coordination, dict) else {}
    return tasks if isinstance(tasks, dict) else {}


def _task_execution_map(
    task_executions: dict[str, dict[str, Any]] | None,
) -> dict[str, dict[str, Any]]:
    return task_executions if isinstance(task_executions, dict) else {}


def _seed_task_reports(
    tasks: dict[str, dict[str, Any]],
    leases: dict[str, dict[str, Any]],
    *,
    coordination_tasks: dict[str, dict[str, Any]],
    execution_map: dict[str, dict[str, Any]],
    paths: object | None,
) -> dict[str, dict[str, Any]]:
    reports: dict[str, dict[str, Any]] = {}
    root = getattr(paths, 'root', None)
    root = root if isinstance(root, Path) else None
    handoffs_dir = getattr(paths, 'handoffs_dir', None)
    handoffs_dir = handoffs_dir if isinstance(handoffs_dir, Path) else None
    completion_claim_context = resolve_completion_claim_context(root)
    for task_id in sorted(tasks):
        reports[task_id] = _seed_task_report(
            task_id,
            tasks[task_id],
            tasks,
            leases.get(task_id) or {},
            execution_map.get(task_id) or {},
            coordination_tasks.get(task_id) or {},
            root=root,
            handoffs_dir=handoffs_dir,
            completion_claim_context=completion_claim_context,
        )
    return reports


def _seed_task_report(
    task_id: str,
    task: dict[str, Any],
    tasks: dict[str, dict[str, Any]],
    lease: dict[str, Any],
    execution: dict[str, Any],
    coordination_report: dict[str, Any],
    *,
    root: Path | None,
    handoffs_dir: Path | None,
    completion_claim_context: dict[str, object] | None,
) -> dict[str, Any]:
    kernel = normalize_task_kernel_metadata_snapshot(task)
    continuity, transition_capsule, handoff_json_ref = _continuity_payload(
        task,
        execution,
        root=root,
        handoffs_dir=handoffs_dir,
    )
    closeout_plan = resolve_task_closeout_plan_sources(
        task,
        task_id=task_id,
        lease=lease,
        execution=execution,
        root=root,
        handoffs_dir=handoffs_dir,
        continuity=continuity,
    )
    lease_state = _lease_state(lease)
    closeout_gap_fields = object_list(closeout_plan.get('closeout_gap_fields'))
    responsible_agent_id = _task_responsible_agent_id(task)
    return {
        'task_id': task_id,
        'status': str(task.get('status') or 'next').strip() or 'next',
        'responsible_agent_id': responsible_agent_id,
        **lease_state,
        'agent_ids': _sorted_valid_tokens(
            [responsible_agent_id, str(lease_state.get('lease_agent_id') or '').strip()]
        ),
        'dependency_task_ids': normalize_task_ids(task.get('depends_on_task_ids')),
        'blocked_dependency_task_ids': _blocked_dependency_task_ids(task, tasks),
        'context_refs': normalize_context_refs(task.get('context_refs')),
        'subject_ids': _sorted_valid_tokens(text_tokens(kernel.get('subject_ids'))),
        'handoff_ready': bool(closeout_plan.get('handoff_ready')),
        'closeout_ready': bool(closeout_plan.get('closeout_ready')),
        'closeout_gap_fields': closeout_gap_fields,
        'handoff_json_ref': handoff_json_ref,
        'next_action': str(
            closeout_plan.get('next_action') or transition_capsule.get('next_action') or ''
        ).strip(),
        'closeout_plan': closeout_plan or {},
        'completion_claims': completion_claims_from_closeout_plan(
            closeout_plan,
            root=root,
            task_branch=str(task.get('task_branch') or '').strip(),
            evidence_context=completion_claim_context,
        ),
        **_coordination_relation_fields(coordination_report),
        'observed_active_agent_ids': set(),
        'observed_coordination_agent_ids': set(),
        'related_task_ids': [],
        'related_agent_ids': [],
        'reasons_by_task': {},
        'last_activity': {},
        '_last_activity_by_agent': {},
    }


def _continuity_payload(
    task: dict[str, Any],
    execution: dict[str, Any],
    *,
    root: Path | None,
    handoffs_dir: Path | None,
) -> tuple[object | None, dict[str, Any], str]:
    continuity = (
        resolve_task_continuity_snapshot(
            task,
            root=root,
            handoffs_dir=handoffs_dir,
            execution=execution,
        )
        if root is not None
        else None
    )
    if continuity is not None:
        return (
            continuity,
            continuity.transition_capsule,
            str(getattr(continuity, 'handoff_json_ref', '') or '').strip(),
        )
    return (
        None,
        _transition_capsule(task, execution),
        str(task.get('handoff_json_ref') or execution.get('handoff_json_ref') or '').strip(),
    )


def _transition_capsule(task: dict[str, Any], execution: dict[str, Any]) -> dict[str, Any]:
    if isinstance(task.get('transition_capsule'), dict) and task.get('transition_capsule'):
        return resolve_transition_capsule_snapshot(task)
    if isinstance(execution.get('transition_capsule'), dict) and execution.get(
        'transition_capsule'
    ):
        return resolve_transition_capsule_snapshot(execution)
    return {}


def _lease_state(lease: dict[str, Any]) -> dict[str, Any]:
    stale = bool(lease.get('stale'))
    lease_agent_id = str(lease.get('agent') or '').strip() if not stale else ''
    force_override_reasons = collect_text_tokens(list(lease.get('force_override_reasons') or []))
    lease_forced = not stale and (bool(lease.get('forced')) or bool(force_override_reasons))
    return {
        'lease_agent_id': lease_agent_id,
        'lease_forced': lease_forced,
        'lease_force_override_reasons': force_override_reasons if lease_forced else [],
        'lease_force_note': str(lease.get('force_note') or '').strip() if lease_forced else '',
    }


def _coordination_relation_fields(coordination_report: dict[str, Any]) -> dict[str, list[str]]:
    report = coordination_report if isinstance(coordination_report, dict) else {}
    return {
        'foreign_active_overlap_task_ids': normalize_task_ids(
            report.get('foreign_active_overlap_task_ids')
        ),
        'foreign_active_shared_task_ids': normalize_task_ids(
            report.get('foreign_active_shared_task_ids')
        ),
        'checkout_conflict_task_ids': normalize_task_ids(report.get('checkout_conflict_task_ids')),
    }


def _link_task_relations(reports: dict[str, dict[str, Any]]) -> None:
    for task_id, report in reports.items():
        _link_dependency_relations(reports, task_id, report)
        _link_conflict_relations(reports, task_id, report)


def _link_dependency_relations(
    reports: dict[str, dict[str, Any]],
    task_id: str,
    report: dict[str, Any],
) -> None:
    for dependency_id in report['dependency_task_ids']:
        _link_task_pair(reports, task_id, dependency_id, 'dependency')
        _link_task_pair(reports, dependency_id, task_id, 'dependent')


def _link_conflict_relations(
    reports: dict[str, dict[str, Any]],
    task_id: str,
    report: dict[str, Any],
) -> None:
    for foreign_id in report['foreign_active_overlap_task_ids']:
        _link_bidirectional(reports, task_id, foreign_id, 'overlap')
    for foreign_id in report['foreign_active_shared_task_ids']:
        _link_bidirectional(reports, task_id, foreign_id, 'shared-file')
    for foreign_id in report['checkout_conflict_task_ids']:
        _link_bidirectional(reports, task_id, foreign_id, 'checkout')


def _finalize_task_reports(reports: dict[str, dict[str, Any]]) -> None:
    for report in reports.values():
        _finalize_task_report(report, reports)


def _finalize_task_report(
    report: dict[str, Any],
    reports: dict[str, dict[str, Any]],
) -> None:
    reasons_by_task = report['reasons_by_task']
    plain_reasons = {
        task_id: _sorted_reasons(reason_set)
        for task_id, reason_set in reasons_by_task.items()
        if reason_set
    }
    report['observed_active_agent_ids'] = _sorted_valid_tokens(report['observed_active_agent_ids'])
    report['observed_coordination_agent_ids'] = _sorted_valid_tokens(
        report['observed_coordination_agent_ids']
    )
    report['reasons_by_task'] = plain_reasons
    report['related_task_ids'] = sorted(plain_reasons)
    report['related_agent_ids'] = _related_agent_ids(report, plain_reasons, reports)


def _related_agent_ids(
    report: dict[str, Any],
    plain_reasons: dict[str, list[str]],
    reports: dict[str, dict[str, Any]],
) -> list[str]:
    related_agents: set[str] = set()
    for related_task_id in plain_reasons:
        related_task = reports.get(related_task_id) or {}
        related_agents.update(_valid_tokens(object_list(related_task.get('agent_ids'))))
    related_agents.discard(report['responsible_agent_id'])
    lease_agent_id = str(report.get('lease_agent_id') or '').strip()
    if lease_agent_id:
        related_agents.discard(lease_agent_id)
    return sorted(related_agents)


def _link_common_values(
    reports: dict[str, dict[str, Any]],
    *,
    field: str,
    reason: str,
) -> None:
    index: dict[str, list[str]] = {}
    for task_id, report in reports.items():
        for value in report.get(field) or []:
            token = str(value or '').strip()
            if token:
                index.setdefault(token, []).append(task_id)
    for task_ids in index.values():
        unique_task_ids = sorted(dict.fromkeys(task_ids))
        if len(unique_task_ids) <= 1:
            continue
        for left_task_id in unique_task_ids:
            for right_task_id in unique_task_ids:
                if left_task_id == right_task_id:
                    continue
                _link_task_pair(reports, left_task_id, right_task_id, reason)


def _link_note_relations(
    reports: dict[str, dict[str, Any]],
    events: list[dict[str, Any]],
) -> None:
    for event in events:
        refs = normalize_context_refs(event_value(event, 'refs'))
        related_task_ids = normalize_task_ids(event_value(event, 'related_task_ids'))
        task_id = event_task_id(event)
        task_ids = collect_text_tokens(
            [task_id] if task_id and task_id in reports else [],
            related_task_ids,
            _task_ids_for_note_refs(reports, refs),
        )
        if len(task_ids) <= 1:
            continue
        for index, left_task_id in enumerate(task_ids):
            for right_task_id in task_ids[index + 1 :]:
                _link_bidirectional(reports, left_task_id, right_task_id, 'note')


def _attach_last_activity(
    reports: dict[str, dict[str, Any]],
    events: list[dict[str, Any]],
) -> None:
    for event in events:
        task_id = event_task_id(event)
        if not task_id or task_id not in reports:
            continue
        activity = {
            'event_id': event_text(event, 'event_id'),
            'ts': event_text(event, 'ts'),
            'type': event_type(event),
            'status': event_text(event, 'status'),
            'execution_disposition': event_text(event, 'execution_disposition'),
            'agent_id': _event_agent_id(event),
            'summary': _event_summary(event),
        }
        reports[task_id]['last_activity'] = activity
        agent_id = str(activity.get('agent_id') or '').strip()
        if not agent_id:
            continue
        activity_by_agent = reports[task_id].get('_last_activity_by_agent')
        activity_by_agent = activity_by_agent if isinstance(activity_by_agent, dict) else {}
        activity_by_agent[agent_id] = dict(activity)
        reports[task_id]['_last_activity_by_agent'] = activity_by_agent


def _attach_heartbeat_scope(
    reports: dict[str, dict[str, Any]],
    heartbeats: list[dict[str, Any]],
) -> None:
    for heartbeat in heartbeats:
        agent_id = str(heartbeat.get('agent_id') or '').strip()
        if not agent_id:
            continue
        heartbeat_scope = _heartbeat_scope_snapshot(heartbeat)
        for task_id in heartbeat_scope['active_task_ids']:
            report = reports.get(task_id)
            if not report:
                continue
            observed_active_agent_ids = report.get('observed_active_agent_ids')
            if isinstance(observed_active_agent_ids, set):
                observed_active_agent_ids.add(agent_id)
        for task_id in heartbeat_scope['coordination_task_ids']:
            report = reports.get(task_id)
            if not report:
                continue
            observed_coordination_agent_ids = report.get('observed_coordination_agent_ids')
            if isinstance(observed_coordination_agent_ids, set):
                observed_coordination_agent_ids.add(agent_id)


def _link_bidirectional(
    reports: dict[str, dict[str, Any]],
    left_task_id: str,
    right_task_id: str,
    reason: str,
) -> None:
    _link_task_pair(reports, left_task_id, right_task_id, reason)
    _link_task_pair(reports, right_task_id, left_task_id, reason)


def _link_task_pair(
    reports: dict[str, dict[str, Any]],
    left_task_id: str,
    right_task_id: str,
    reason: str,
) -> None:
    if left_task_id == right_task_id:
        return
    left_report = reports.get(left_task_id)
    if not left_report or right_task_id not in reports:
        return
    reasons_by_task = left_report['reasons_by_task']
    reason_set = reasons_by_task.setdefault(right_task_id, set())
    if isinstance(reason_set, set):
        reason_set.add(reason)


def _task_ids_for_note_refs(
    reports: dict[str, dict[str, Any]],
    refs: list[str],
) -> list[str]:
    task_ids: list[str] = []
    ref_set = set(refs)
    if not ref_set:
        return task_ids
    for task_id, report in reports.items():
        context_refs = set(normalize_context_refs(report.get('context_refs')))
        if context_refs.intersection(ref_set):
            task_ids.append(task_id)
    return sorted(task_ids)
