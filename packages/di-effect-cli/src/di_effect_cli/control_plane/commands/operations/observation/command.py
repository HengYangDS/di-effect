"""Control-plane observation command and freshness helpers.

Responsibility: acknowledge explicit control-plane observation and expose one
shared freshness gate for mutation/decision command surfaces.
Usage: call run_observe() from CLI wiring and resolve_agent_observation_gate()
or resolve_agent_mutation_gate() from command handlers that must fail closed on
lagging observation state or broken kernel convergence.
Boundary: writes heartbeat observation markers only when explicitly invoked.
"""

# ============================================================================
# Imports
# ============================================================================

from inspect import Parameter
from inspect import signature
from typing import Callable
from typing import Dict
from typing import List

from di_effect_cli.control_plane.commands.operations.observation.gate import (
    DEFAULT_AWARENESS_SURFACE,
)
from di_effect_cli.control_plane.commands.operations.observation.gate import (
    awareness_surface_policy,
)
from di_effect_cli.control_plane.commands.operations.observation.gate import (
    effective_observation_gate_awareness,
)
from di_effect_cli.control_plane.commands.operations.observation.gate import (
    effective_observation_gate_view,
)
from di_effect_cli.control_plane.commands.operations.observation.gate import (
    observation_gate_blocking_state,
)
from di_effect_cli.control_plane.commands.operations.observation.gate import observation_state_token
from di_effect_cli.control_plane.commands.operations.observation.remediation import (
    observation_gate_blocking_reasons,
)
from di_effect_cli.control_plane.commands.operations.observation.remediation import (
    observation_gate_error_message,
)
from di_effect_cli.control_plane.commands.operations.observation.remediation import (
    observation_gate_remediation,
)
from di_effect_cli.control_plane.commands.operations.observation.remediation import observed_marker
from di_effect_cli.control_plane.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.control_plane.core.identity import get_agent_id
from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.core.identity import normalize_task_ids
from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_cli.control_plane.io.output import emit_json
from di_effect_cli.control_plane.io.output import fail
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.payload.coercion import object_list
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.runtime.observation import ack_agent_observation
from di_effect_cli.control_plane.state.runtime.observation import project_agent_awareness
from di_effect_cli.control_plane.state.views.board import sync_control_plane_views
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    gated_awareness_payload,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    normalized_agent_views,
)
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    agent_coordination_section,
)
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    coordination_edges_section,
)
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    coordination_priority_section,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.payload import (
    sync_state_payload,
)
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.reporting.structured import emit_structured_report
from di_effect_tooling.repo.control_plane.convergence import convergence_action_gate
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_observe(args: RuntimeNamespace) -> int:
    """Acknowledge that the active agent has read the current control plane."""
    paths = get_paths()
    agent_id = str(get_agent_id(args) or '').strip()
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    session_error = checkout_single_writer_error(paths.root, current_agent_id=agent_id)
    if session_error:
        return fail(session_error)
    coordination_task_ids = normalize_task_ids(getattr(args, 'task', ()) or ())
    extra_context_refs = normalize_context_refs(getattr(args, 'ref', ()) or ())
    finalize_agent_observation_sync(
        agent_id,
        paths=paths,
        resolve_snapshot_fn=resolve_control_plane_snapshot,
        ack_observation_fn=ack_agent_observation,
        sync_control_plane_views_fn=sync_control_plane_views,
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
    )
    refreshed_snapshot = resolve_control_plane_snapshot(paths=paths)
    observation_gate = resolve_agent_observation_gate(
        refreshed_snapshot,
        agent_id,
        action_label='observation acknowledgement',
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
        force=True,
    )
    awareness = mapping_payload(observation_gate.get('awareness'))
    agent_view = mapping_payload(observation_gate.get('agent_view'))
    json_lines = bool(getattr(args, 'json_lines', False))
    json_output = bool(getattr(args, 'json', False) or json_lines)
    if json_output:
        awareness_payload = gated_awareness_payload(
            awareness,
            agent_id=agent_id,
            agent_view=agent_view,
        )
        emit_json(
            {
                'agent_id': agent_id,
                'observed_task_ids': coordination_task_ids,
                'observed_context_refs': extra_context_refs,
                'sync_state': sync_state_payload(
                    refreshed_snapshot,
                    awareness=awareness,
                    agent_id=agent_id,
                ),
                'awareness': awareness_payload,
            },
            json_lines=json_lines,
        )
        return 0
    task_label = ', '.join(coordination_task_ids) if coordination_task_ids else '(none)'
    ref_label = ', '.join(extra_context_refs) if extra_context_refs else '(none)'
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Agent', agent_id),
                ('Observed marker', observed_marker(agent_view)),
                ('Observation state', str(agent_view.get('observation_state') or '')),
                ('Unread updates', int_token(agent_view.get('unread_count'))),
                ('Observation lag (s)', int_token(agent_view.get('observation_lag_seconds'))),
                ('Observed tasks', task_label),
                ('Observed refs', ref_label),
            ],
        )
    ]
    if agent_view:
        sections.append(
            agent_coordination_section(
                agent_view,
                title='Observation',
                candidate_task_id=coordination_task_ids[0] if coordination_task_ids else '',
            )
        )
    sections.append(
        coordination_priority_section(
            awareness,
            agent_id=agent_id,
            task_id=coordination_task_ids[0] if len(coordination_task_ids) == 1 else '',
        )
    )
    sections.append(
        coordination_edges_section(
            awareness,
            agent_id=agent_id,
            task_id=coordination_task_ids[0] if len(coordination_task_ids) == 1 else '',
        )
    )
    emit_structured_report(
        'Observation Acknowledged',
        sections,
        report_type='observation_acknowledged',
    )
    return 0


def resolve_agent_observation_gate(
    snapshot: DynamicValue,
    agent_id: str,
    *,
    action_label: str,
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
    force: bool = False,
    force_available: bool = True,
    require_current_heartbeat: bool = False,
    project_awareness_fn: Callable[..., Dict[str, object]] = project_agent_awareness,
) -> Dict[str, object]:
    """Return one fail-closed observation gate payload for the selected agent."""
    token = str(agent_id or '').strip()
    base_awareness = getattr(snapshot, 'awareness', {})
    if not token:
        awareness = base_awareness if isinstance(base_awareness, dict) else {}
        return {
            'awareness': awareness,
            'projected_awareness': awareness,
            'agent_view': {},
            'action': action_label,
            'status': 'ok',
            'blocked': False,
            'message': '',
            'blocking_reasons': [],
            'remediation': [],
            'error': '',
        }
    task_ids = normalize_task_ids(coordination_task_ids)
    context_refs = normalize_context_refs(extra_context_refs)
    base_awareness = base_awareness if isinstance(base_awareness, dict) else {}
    base_agent_views = normalized_agent_views(base_awareness)
    base_agent_known = token in base_agent_views
    base_agent_view = base_agent_views.get(token) or {}
    projected_awareness = project_awareness_fn(
        token,
        snapshot,
        coordination_task_ids=task_ids,
        extra_context_refs=context_refs,
    )
    projected_agent_view = normalized_agent_views(projected_awareness).get(token) or {}
    agent_view = effective_observation_gate_view(
        base_agent_view,
        projected_agent_view,
        agent_id=token,
        base_agent_known=base_agent_known,
        require_current_heartbeat=require_current_heartbeat,
    )
    blocking_state = observation_gate_blocking_state(
        base_agent_view,
        projected_agent_view,
        base_agent_known=base_agent_known,
        require_current_heartbeat=require_current_heartbeat,
    )
    awareness = effective_observation_gate_awareness(
        base_awareness,
        projected_awareness,
        agent_id=token,
        agent_view=agent_view,
        blocking_state=blocking_state,
        require_current_heartbeat=require_current_heartbeat,
    )
    error = ''
    blocking_reasons: List[str] = []
    remediation: List[Dict[str, object]] = []
    if not force and blocking_state:
        blocking_reasons = observation_gate_blocking_reasons(
            agent_id=token,
            agent_view=agent_view,
            blocking_state=blocking_state,
            action_label=action_label,
        )
        error = observation_gate_error_message(
            agent_id=token,
            action_label=action_label,
            agent_view=agent_view,
            blocking_state=blocking_state,
            coordination_task_ids=task_ids,
            extra_context_refs=context_refs,
            force_available=force_available,
        )
        remediation = observation_gate_remediation(
            agent_view=agent_view,
            blocking_state=blocking_state,
            coordination_task_ids=task_ids,
            extra_context_refs=context_refs,
        )
    return {
        'awareness': awareness,
        'projected_awareness': projected_awareness,
        'agent_view': agent_view,
        'action': action_label,
        'status': 'blocked' if blocking_reasons else 'ok',
        'blocked': bool(blocking_reasons),
        'message': error,
        'blocking_reasons': blocking_reasons,
        'remediation': remediation,
        'error': error,
    }


def resolve_agent_mutation_gate(
    snapshot: DynamicValue,
    agent_id: str,
    *,
    action_label: str,
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
    force: bool = False,
    force_available: bool = True,
    require_current_heartbeat: bool = True,
    project_awareness_fn: Callable[..., Dict[str, object]] = project_agent_awareness,
    convergence_gate_fn: Callable[..., Dict[str, object]] = convergence_action_gate,
) -> Dict[str, object]:
    """Return one unified fail-closed mutation gate for observation and convergence."""
    observation_gate = resolve_agent_observation_gate(
        snapshot,
        agent_id,
        action_label=action_label,
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
        force=force,
        force_available=force_available,
        require_current_heartbeat=require_current_heartbeat,
        project_awareness_fn=project_awareness_fn,
    )
    sync_state = _mutation_gate_sync_state(
        snapshot,
        observation_gate=observation_gate,
        agent_id=agent_id,
    )
    if observation_gate.get('blocked'):
        return _mutation_gate_with_sync_state(observation_gate, sync_state)
    convergence_gate = convergence_gate_fn(
        getattr(snapshot, 'convergence', {}),
        action_label=action_label,
    )
    if not convergence_gate.get('blocked'):
        sync_gate = _sync_state_mutation_gate(
            observation_gate,
            sync_state=sync_state,
            action_label=action_label,
        )
        if sync_gate.get('blocked'):
            return sync_gate
        return _mutation_gate_with_sync_state(observation_gate, sync_state)
    message = str(convergence_gate.get('message') or convergence_gate.get('error') or '')
    blocking_reasons = object_list(convergence_gate.get('blocking_reasons'))
    if not blocking_reasons and message:
        blocking_reasons = [message]
    return _mutation_gate_with_sync_state(
        {
            'awareness': observation_gate.get('awareness')
            if isinstance(observation_gate.get('awareness'), dict)
            else {},
            'projected_awareness': observation_gate.get('projected_awareness')
            if isinstance(observation_gate.get('projected_awareness'), dict)
            else {},
            'agent_view': observation_gate.get('agent_view')
            if isinstance(observation_gate.get('agent_view'), dict)
            else {},
            'action': str(convergence_gate.get('action') or action_label or '').strip(),
            'status': str(convergence_gate.get('status') or 'blocked').strip() or 'blocked',
            'blocked': True,
            'message': message,
            'blocking_reasons': blocking_reasons,
            'remediation': object_list(convergence_gate.get('remediation')),
            'error': str(convergence_gate.get('error') or message),
        },
        sync_state,
    )


def resolve_agent_mutation_error(
    snapshot: DynamicValue,
    agent_id: str,
    *,
    action_label: str,
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
    force: bool = False,
    force_available: bool = True,
    require_current_heartbeat: bool = True,
    project_awareness_fn: Callable[..., Dict[str, object]] = project_agent_awareness,
    convergence_gate_fn: Callable[..., Dict[str, object]] = convergence_action_gate,
) -> str:
    """Return one user-facing mutation gate error string, if present."""
    return str(
        resolve_agent_mutation_gate(
            snapshot,
            agent_id,
            action_label=action_label,
            coordination_task_ids=coordination_task_ids,
            extra_context_refs=extra_context_refs,
            force=force,
            force_available=force_available,
            require_current_heartbeat=require_current_heartbeat,
            project_awareness_fn=project_awareness_fn,
            convergence_gate_fn=convergence_gate_fn,
        ).get('error')
        or ''
    )


def resolve_agent_awareness(
    snapshot: DynamicValue,
    agent_id: str,
    *,
    surface: str = DEFAULT_AWARENESS_SURFACE,
    action_label: str = '',
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
    project_awareness_fn: Callable[..., Dict[str, object]] = project_agent_awareness,
) -> Dict[str, object]:
    """Return awareness for one surface mode, defaulting to the report surface."""
    awareness = getattr(snapshot, 'awareness', {})
    awareness = awareness if isinstance(awareness, dict) else {}
    token = str(agent_id or '').strip()
    if not token:
        return awareness
    policy = awareness_surface_policy(surface)
    observation_gate = resolve_agent_observation_gate(
        snapshot,
        token,
        action_label=str(action_label or '').strip() or f'{surface} awareness for {token}',
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
        force=True,
        require_current_heartbeat=bool(policy['require_current_heartbeat']),
        project_awareness_fn=project_awareness_fn,
    )
    payload = resolve_observation_gate_awareness(observation_gate, surface=surface)
    return payload if isinstance(payload, dict) else awareness


def resolve_observation_gate_awareness(
    observation_gate: object,
    *,
    surface: str = DEFAULT_AWARENESS_SURFACE,
) -> Dict[str, object]:
    """Return the selected awareness surface from one observation gate result."""
    payload = mapping_payload(observation_gate)
    policy = awareness_surface_policy(surface)
    agent_view = mapping_payload(payload.get('agent_view'))
    projected = mapping_payload(payload.get('projected_awareness'))
    if projected and (
        not bool(policy['projected_only_when_current'])
        or observation_state_token(agent_view) == 'current'
    ):
        return projected
    return mapping_payload(payload.get('awareness'))


def finalize_agent_observation_sync(
    agent_id: str,
    *,
    paths: DynamicValue,
    resolve_snapshot_fn: Callable[..., DynamicValue],
    ack_observation_fn: Callable[..., None] = ack_agent_observation,
    sync_control_plane_views_fn: Callable[..., object] = sync_control_plane_views,
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
    preserve_empty_task_ids: bool = False,
    preserve_empty_context_refs: bool = False,
) -> None:
    """Acknowledge the writer's latest observation and refresh derived views."""
    snapshot = resolve_snapshot_fn(paths=paths)
    task_ids = normalize_task_ids(coordination_task_ids)
    context_refs = normalize_context_refs(extra_context_refs)
    ack_kwargs = {}
    if task_ids or preserve_empty_task_ids:
        ack_kwargs['coordination_task_ids'] = task_ids
    if context_refs or preserve_empty_context_refs:
        ack_kwargs['extra_context_refs'] = context_refs
    ack_observation_fn(agent_id, snapshot, **ack_kwargs)
    refreshed_snapshot = resolve_snapshot_fn(paths=paths)
    _sync_control_plane_views_for_agent(
        sync_control_plane_views_fn,
        snapshot=refreshed_snapshot,
        agent_id=agent_id,
    )
    post_sync_snapshot = resolve_snapshot_fn(paths=paths)
    ack_observation_fn(agent_id, post_sync_snapshot, **ack_kwargs)
    post_ack_snapshot = resolve_snapshot_fn(paths=paths)
    _sync_control_plane_views_for_agent(
        sync_control_plane_views_fn,
        snapshot=post_ack_snapshot,
        agent_id=agent_id,
        emit_coordination_events=False,
    )


def _sync_control_plane_views_for_agent(
    sync_control_plane_views_fn: Callable[..., object],
    *,
    snapshot: object,
    agent_id: str,
    emit_coordination_events: bool = True,
) -> object:
    kwargs: Dict[str, object] = {'snapshot': snapshot}
    if _call_accepts_keyword(sync_control_plane_views_fn, 'current_agent_id'):
        kwargs['current_agent_id'] = agent_id
    if _call_accepts_keyword(sync_control_plane_views_fn, 'emit_coordination_events'):
        kwargs['emit_coordination_events'] = emit_coordination_events
    return sync_control_plane_views_fn(**kwargs)


def _call_accepts_keyword(callable_obj: Callable[..., object], keyword: str) -> bool:
    """Return whether one callable advertises a keyword or generic kwargs."""
    try:
        parameters = signature(callable_obj).parameters
    except (TypeError, ValueError):
        return False
    if keyword in parameters:
        return True
    return any(parameter.kind == Parameter.VAR_KEYWORD for parameter in parameters.values())


# ============================================================================
# Private Helpers
# ============================================================================


def _mutation_gate_sync_state(
    snapshot: DynamicValue,
    *,
    observation_gate: Dict[str, object],
    agent_id: str,
) -> Dict[str, object]:
    """Return the sync-state contract view attached to every mutation gate."""
    awareness = mapping_payload(observation_gate.get('awareness'))
    return sync_state_payload(snapshot, awareness=awareness, agent_id=agent_id)


def _sync_state_mutation_gate(
    observation_gate: Dict[str, object],
    *,
    sync_state: Dict[str, object],
    action_label: str,
) -> Dict[str, object]:
    """Return a fail-closed mutation gate when sync-state requires refresh."""
    if not bool(sync_state.get('blocked') or sync_state.get('refresh_required')):
        return _mutation_gate_with_sync_state(observation_gate, sync_state)
    message = _sync_state_mutation_message(sync_state, action_label=action_label)
    awareness = mapping_payload(observation_gate.get('awareness'))
    projected_awareness = mapping_payload(observation_gate.get('projected_awareness'))
    agent_view = mapping_payload(observation_gate.get('agent_view'))
    followups = sync_state.get('followups')
    remediation = list(followups) if isinstance(followups, list) else []
    return {
        'awareness': awareness,
        'projected_awareness': projected_awareness,
        'agent_view': agent_view,
        'sync_state': sync_state,
        'action': str(action_label or '').strip(),
        'status': 'blocked',
        'blocked': True,
        'message': message,
        'blocking_reasons': [message],
        'remediation': remediation,
        'error': message,
    }


def _mutation_gate_with_sync_state(
    gate: Dict[str, object],
    sync_state: Dict[str, object],
) -> Dict[str, object]:
    """Attach sync-state without changing the dominant gate decision."""
    payload = dict(gate)
    payload['sync_state'] = sync_state
    return payload


def _sync_state_mutation_message(sync_state: Dict[str, object], *, action_label: str) -> str:
    raw_reasons = sync_state.get('reasons')
    raw_reasons = raw_reasons if isinstance(raw_reasons, list) else [raw_reasons]
    reasons = [str(item or '').strip() for item in raw_reasons if str(item or '').strip()]
    reason_text = ', '.join(reasons) if reasons else 'blocked'
    detail = str(sync_state.get('message') or '').strip()
    suffix = f': {detail}' if detail else ''
    return 'Sync-state reason {} blocks {}; follow sync_state.followups before retrying{}'.format(
        reason_text,
        str(action_label or '').strip() or 'mutation',
        suffix,
    )
