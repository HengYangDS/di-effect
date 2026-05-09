"""Control-plane task handoff commands.

Responsibility: Capture structured task handoff capsules for cross-chat recovery.
Usage: Call run_task_handoff() from CLI wiring when one task needs a durable handoff record.
Boundary: Writes only task-scoped handoff artifacts under the local control-plane runtime root.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.commands.operations.observation.command import (
    finalize_agent_observation_sync,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_awareness,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_mutation_error,
)
from di_effect_cli.control_plane.commands.tasking.handoff.capsule import build_handoff_payload
from di_effect_cli.control_plane.commands.tasking.handoff.capsule import handoff_closeout_error
from di_effect_cli.control_plane.commands.tasking.handoff.capsule import render_handoff_markdown
from di_effect_cli.control_plane.commands.tasking.handoff.convergence import (
    _handoff_execution_convergence_error,
)
from di_effect_cli.control_plane.commands.tasking.handoff.convergence import (
    _handoff_payload_convergence_error,
)
from di_effect_cli.control_plane.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.control_plane.core.identity import get_agent_id
from di_effect_cli.control_plane.core.identity import validate_task_id
from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_cli.control_plane.io.output import fail
from di_effect_cli.control_plane.io.paths import ensure_layout
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.io.paths import handoff_json_path
from di_effect_cli.control_plane.io.paths import handoff_markdown_path
from di_effect_cli.control_plane.io.paths import path_ref
from di_effect_cli.control_plane.state.analysis.closeout.plan import closeout_plan_summary_lines
from di_effect_cli.control_plane.state.analysis.closeout.plan import (
    resolve_transition_closeout_plan,
)
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.runtime.observation import ack_agent_observation
from di_effect_cli.control_plane.state.runtime.observation import project_agent_awareness
from di_effect_cli.control_plane.state.storage.events import append_event
from di_effect_cli.control_plane.state.views.board import sync_control_plane_views
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    coordination_action_sections,
)
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.tokens.text import first_text_token
from di_effect_core.normalize.tokens.text import text_token
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.task_execution.binding import (
    task_execution_binding_from_checkout_metadata,
)
from di_effect_tooling.repo.task_execution.store.paths import TaskExecutionStorePaths
from di_effect_tooling.repo.task_execution.store.registry import current_execution_for_task
from di_effect_tooling.repo.task_execution.transitions import record_task_execution_state

# ============================================================================
# Public API
# ============================================================================


def run_task_handoff(args: RuntimeNamespace) -> int:
    """Write one structured handoff capsule for a task."""
    paths = get_paths()
    preflight_error = _handoff_preflight_error(args=args, paths=paths)
    if preflight_error:
        return fail(preflight_error)
    context, context_error = _load_task_handoff_context(args=args, paths=paths)
    if context is None:
        return fail(context_error)
    persisted, persist_error = _persist_task_handoff(args=args, context=context)
    if persisted is None:
        return fail(persist_error)
    _record_task_handoff_event(args=args, context=context, persisted=persisted)
    if bool(getattr(args, 'quiet', False)):
        return 0
    closeout_plan = resolve_transition_closeout_plan(
        mapping_payload(persisted.payload.get('transition_capsule')),
        task_id=args.task_id,
        handoff_json_ref=persisted.handoff_json_ref,
        handoff_ready=True,
    )
    closeout_state = first_text_token(closeout_plan.get('label'), closeout_plan.get('state'))
    _emit_coordination_action_report(
        'Task Handoff Recorded',
        rows=[
            ('Task', args.task_id),
            ('Agent', context.agent_id),
            ('Execution', persisted.execution['execution_id']),
            ('Closeout', closeout_state),
            ('Next action', str(persisted.payload.get('next_action') or '')),
        ],
        snapshot=resolve_control_plane_snapshot(paths=context.paths),
        agent_id=context.agent_id,
        task_id=args.task_id,
        details=_handoff_report_details(persisted=persisted, closeout_plan=closeout_plan),
    )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _TaskHandoffContext:
    agent_id: str
    paths: RuntimeNamespace
    execution_store: TaskExecutionStorePaths
    task: Dict[str, object]
    lease: Dict[str, object]


@frozen
class _PersistedTaskHandoff:
    payload: Dict[str, object]
    execution: Dict[str, object]
    markdown_path: Path
    json_path: Path
    handoff_markdown_ref: str
    handoff_json_ref: str


def _finalize_task_handoff_mutation(
    *,
    agent_id: str,
    paths: RuntimeNamespace,
    coordination_task_ids: object = (),
) -> None:
    """Acknowledge the latest handoff mutation and refresh derived views."""
    finalize_agent_observation_sync(
        agent_id,
        paths=paths,
        resolve_snapshot_fn=resolve_control_plane_snapshot,
        ack_observation_fn=ack_agent_observation,
        sync_control_plane_views_fn=sync_control_plane_views,
        coordination_task_ids=coordination_task_ids,
        preserve_empty_task_ids=True,
    )


def _handoff_preflight_error(*, args: RuntimeNamespace, paths: RuntimeNamespace) -> str:
    session_error = checkout_single_writer_error(paths.root)
    if session_error:
        return session_error
    return _handoff_input_error(args)


def _load_task_handoff_context(
    *,
    args: RuntimeNamespace,
    paths: RuntimeNamespace,
) -> Tuple[Optional[_TaskHandoffContext], str]:
    agent_id = text_token(get_agent_id(args))
    ensure_layout(paths=paths)
    snapshot = resolve_control_plane_snapshot(paths=paths)
    task = snapshot.tasks.get(args.task_id)
    if task is None:
        return None, 'Task not found. Use task add first.'
    lease = dict(snapshot.leases.get(args.task_id) or {})
    lease_error = _handoff_lease_error(
        task_id=args.task_id,
        lease=lease,
        agent_id=agent_id,
        force=bool(getattr(args, 'force', False)),
    )
    if lease_error:
        return None, lease_error
    observation_error = _handoff_observation_error(
        snapshot=snapshot,
        agent_id=agent_id,
        task_id=args.task_id,
        force=bool(getattr(args, 'force', False)),
    )
    if observation_error:
        return None, observation_error
    preview_error = _handoff_preview_error(args=args, agent_id=agent_id, task=task, lease=lease)
    if preview_error:
        return None, preview_error
    return (
        _TaskHandoffContext(
            agent_id=agent_id,
            paths=paths,
            execution_store=paths.execution_store,
            task=task,
            lease=lease,
        ),
        '',
    )


def _handoff_lease_error(
    *,
    task_id: str,
    lease: Dict[str, object],
    agent_id: str,
    force: bool,
) -> str:
    lease_agent_id = text_token(lease.get('agent'))
    if not lease or lease_agent_id in ('', agent_id) or force:
        return ''
    return 'Task {} is leased to {}. Use --force to override.'.format(
        task_id,
        lease_agent_id or 'unknown',
    )


def _handoff_observation_error(
    *,
    snapshot: object,
    agent_id: str,
    task_id: str,
    force: bool,
) -> str:
    return resolve_agent_mutation_error(
        snapshot,
        agent_id,
        action_label=f'task handoff for {task_id}',
        coordination_task_ids=[task_id],
        force=force,
        force_available=True,
        require_current_heartbeat=True,
        project_awareness_fn=project_agent_awareness,
    )


def _handoff_preview_error(
    *,
    args: RuntimeNamespace,
    agent_id: str,
    task: Dict[str, object],
    lease: Dict[str, object],
) -> str:
    preview_payload = build_handoff_payload(
        args,
        agent_id=agent_id,
        task=task,
        lease=lease,
        execution={},
    )
    return handoff_closeout_error(task_id=args.task_id, payload=preview_payload)


def _handoff_input_error(args: RuntimeNamespace) -> str:
    """Return one user-facing input error for a task handoff command."""
    error = validate_task_id(args.task_id)
    if error:
        return error
    if not get_agent_id(args):
        return AGENT_ID_REQUIRED_MESSAGE
    last_step = text_token(getattr(args, 'last_step', ''))
    if not last_step:
        return 'Last step cannot be empty.'
    next_action = text_token(getattr(args, 'next_action', ''))
    if not next_action:
        return 'Next action cannot be empty.'
    return ''


def _persist_task_handoff(
    *,
    args: RuntimeNamespace,
    context: _TaskHandoffContext,
) -> Tuple[Optional[_PersistedTaskHandoff], str]:
    initial_execution = _record_initial_handoff_execution(args=args, context=context)
    payload = build_handoff_payload(
        args,
        agent_id=context.agent_id,
        task=context.task,
        lease=context.lease,
        execution=initial_execution,
    )
    closeout_error = handoff_closeout_error(task_id=args.task_id, payload=payload)
    if closeout_error:
        return None, closeout_error
    markdown_path, json_path = _write_handoff_capsule(
        args.task_id,
        payload,
        handoffs_dir=context.paths.handoffs_dir,
    )
    handoff_markdown_ref = path_ref(markdown_path, root=context.paths.root)
    handoff_json_ref = path_ref(json_path, root=context.paths.root)
    execution = _record_persisted_handoff_execution(
        args=args,
        context=context,
        payload=payload,
        handoff_json_ref=handoff_json_ref,
        execution_id=str(initial_execution.get('execution_id') or ''),
    )
    convergence_error = _handoff_convergence_error(
        task_id=args.task_id,
        markdown_path=markdown_path,
        json_path=json_path,
        handoff_json_ref=handoff_json_ref,
        payload=payload,
        execution_store=context.execution_store,
        execution_id=str(execution.get('execution_id') or ''),
    )
    if convergence_error:
        return None, convergence_error
    return (
        _PersistedTaskHandoff(
            payload=payload,
            execution=execution,
            markdown_path=markdown_path,
            json_path=json_path,
            handoff_markdown_ref=handoff_markdown_ref,
            handoff_json_ref=handoff_json_ref,
        ),
        '',
    )


def _record_initial_handoff_execution(
    *,
    args: RuntimeNamespace,
    context: _TaskHandoffContext,
) -> Dict[str, object]:
    execution = record_task_execution_state(
        args.task_id,
        disposition='handoff',
        binding=task_execution_binding_from_checkout_metadata(
            task_branch=first_text_token(
                context.task.get('task_branch'),
                context.lease.get('task_branch'),
            ),
            agent_id=context.agent_id,
            checkout_metadata=context.lease,
        ),
        explicit_execution_id=text_token(context.lease.get('execution_id')),
        transitions=context.task.get('transitions'),
        store=context.execution_store,
    )
    if execution is None:
        raise RuntimeError('Execution binding unexpectedly returned no record.')
    return execution


def _record_persisted_handoff_execution(
    *,
    args: RuntimeNamespace,
    context: _TaskHandoffContext,
    payload: Dict[str, object],
    handoff_json_ref: str,
    execution_id: str,
) -> Dict[str, object]:
    execution = record_task_execution_state(
        args.task_id,
        disposition='handoff',
        handoff_json_ref=handoff_json_ref,
        transition_capsule=mapping_payload(payload.get('transition_capsule')),
        binding=task_execution_binding_from_checkout_metadata(
            task_branch=str(payload.get('task_branch') or ''),
            agent_id=context.agent_id,
            checkout_metadata=payload,
        ),
        explicit_execution_id=execution_id,
        transitions=context.task.get('transitions'),
        store=context.execution_store,
    )
    if execution is None:
        raise RuntimeError('Execution handoff unexpectedly returned no record.')
    return execution


def _write_handoff_capsule(
    task_id: str,
    payload: Dict[str, object],
    *,
    handoffs_dir: Path,
) -> tuple:
    markdown_path = handoff_markdown_path(task_id, handoffs_dir=handoffs_dir)
    json_path = handoff_json_path(task_id, handoffs_dir=handoffs_dir)
    write_text_path(
        markdown_path,
        render_handoff_markdown(payload),
        encoding='utf-8',
        newline='\n',
    )
    write_json_document(
        json_path,
        payload,
        indent=2,
        sort_keys=True,
        ensure_ascii=True,
        encoding='utf-8',
        newline='\n',
    )
    return markdown_path, json_path


def _handoff_convergence_error(
    *,
    task_id: str,
    markdown_path: Path,
    json_path: Path,
    handoff_json_ref: str,
    payload: Dict[str, object],
    execution_store: TaskExecutionStorePaths,
    execution_id: str,
) -> str:
    """Return one post-write convergence error for handoff projection state."""
    normalized_execution_id = text_token(execution_id)
    payload_error = _handoff_payload_convergence_error(
        task_id=task_id,
        markdown_path=markdown_path,
        json_path=json_path,
        expected_payload=payload,
        execution_id=normalized_execution_id,
    )
    if payload_error:
        return payload_error
    execution = current_execution_for_task(task_id, store=execution_store) or {}
    return _handoff_execution_convergence_error(
        task_id=task_id,
        execution=execution,
        execution_id=normalized_execution_id,
        handoff_json_ref=handoff_json_ref,
        expected_payload=payload,
    )


def _record_task_handoff_event(
    *,
    args: RuntimeNamespace,
    context: _TaskHandoffContext,
    persisted: _PersistedTaskHandoff,
) -> None:
    append_event(
        {
            'type': 'task.handoff',
            'agent': context.agent_id,
            'task_id': args.task_id,
            'handoff_json_ref': persisted.handoff_json_ref,
            'transition_capsule': persisted.payload['transition_capsule'],
            'execution_id': persisted.execution['execution_id'],
            'execution_disposition': persisted.execution['disposition'],
        },
        paths=context.paths,
    )
    _finalize_task_handoff_mutation(
        agent_id=context.agent_id,
        paths=context.paths,
        coordination_task_ids=[args.task_id],
    )


def _emit_coordination_action_report(
    title: str,
    *,
    rows: List[Tuple[str, object]],
    snapshot: object,
    agent_id: str,
    task_id: str = '',
    details: Optional[List[str]] = None,
) -> None:
    """Emit one handoff report with current coordination context."""
    awareness = resolve_agent_awareness(
        snapshot,
        agent_id,
        action_label='task handoff report',
        coordination_task_ids=[task_id] if task_id else (),
    )
    sections = coordination_action_sections(
        rows=rows,
        awareness=awareness,
        agent_id=agent_id,
        task_id=task_id,
        details=details,
    )
    emit_report(
        render_report_payload(title, sections),
        report_type='task_handoff',
        report_title=title,
        report_sections=sections,
    )


def _handoff_report_details(
    *,
    persisted: _PersistedTaskHandoff,
    closeout_plan: Dict[str, object],
) -> List[str]:
    details: List[str] = list(closeout_plan_summary_lines(closeout_plan))
    details.extend(
        [
            f'Handoff markdown: {persisted.handoff_markdown_ref}',
            f'Handoff JSON: {persisted.handoff_json_ref}',
            'Last step: {}'.format(str(persisted.payload.get('last_step') or '')),
        ]
    )
    rollback_hint = text_token(closeout_plan.get('rollback_hint'))
    if rollback_hint:
        details.append(f'rollback hint: {rollback_hint}')
    return details
