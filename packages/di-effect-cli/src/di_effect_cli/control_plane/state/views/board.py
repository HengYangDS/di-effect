"""Control-plane board rendering.

Responsibility: Render and persist the control-plane board projection.
Usage: Call render_board_text() or sync_control_plane_views() from CLI and runtime orchestration.
Boundary: Reads snapshots and writes board artifacts only through explicit sync helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import cast

from di_effect_cli.control_plane.core.text import preview_tokens
from di_effect_cli.control_plane.core.time import now_ts
from di_effect_cli.control_plane.core.worktree import require_checkout_single_writer
from di_effect_cli.control_plane.state.analysis.control.snapshot import ControlPlaneSnapshot
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.analysis.task.states import STATE_PROJECTION_ORDER
from di_effect_cli.control_plane.state.runtime.coordination import sync_coordination_runtime
from di_effect_cli.control_plane.state.runtime.directives import load_runtime_directive
from di_effect_cli.control_plane.state.views._board_tasks import _checkout_summary
from di_effect_cli.control_plane.state.views._board_tasks import _status_section_lines
from di_effect_cli.control_plane.state.views.board_coordination import heartbeat_awareness_meta
from di_effect_cli.control_plane.state.views.board_coordination import render_coordination_edges
from di_effect_cli.control_plane.state.views.board_coordination import (
    render_coordination_priorities,
)
from di_effect_cli.control_plane.state.views.board_coordination import render_coordination_radar
from di_effect_cli.control_plane.state.views.board_coordination import (
    render_recent_coordination_events,
)
from di_effect_cli.control_plane.state.views.convergence import convergence_board_lines
from di_effect_compat.runtime.attrs import evolve
from di_effect_compat.runtime.attrs import has
from di_effect_tooling.repo.control_plane.checkout import canonical_checkout_metadata
from di_effect_tooling.repo.control_plane.directives import evaluate_agent_directive_ack
from di_effect_tooling.repo.control_plane.directives import summarize_directive_compliance
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

STALE_AGENT_WARNING_SECONDS = 120
COORDINATION_PAIR_LABEL_MIN_AGENT_COUNT = 2
COORDINATION_EDGE_PREVIEW_LIMIT = 6
COORDINATION_PRIORITY_PREVIEW_LIMIT = 6

# ============================================================================
# Public API
# ============================================================================


def render_board_text(*, snapshot: object = None) -> str:
    """Return the rendered control-plane board text for one snapshot."""
    resolved_snapshot = _resolve_board_snapshot(snapshot)
    return '\n'.join(_render_board_lines(resolved_snapshot)) + '\n'


def sync_board(
    *,
    snapshot: object = None,
    enforce_single_writer: bool = True,
    current_agent_id: object = None,
) -> None:
    """Persist the control-plane board view to disk for one snapshot."""
    resolved_snapshot = _resolve_board_snapshot(snapshot)
    if enforce_single_writer:
        require_checkout_single_writer(
            getattr(resolved_snapshot.paths, 'root', None)
            or getattr(resolved_snapshot.paths, 'checkout_root', None),
            current_agent_id=current_agent_id,
        )
    write_text_path(
        resolved_snapshot.paths.board_file,
        render_board_text(snapshot=resolved_snapshot),
        encoding='utf-8',
        newline='\n',
    )


def sync_control_plane_views(
    *,
    snapshot: object = None,
    emit_coordination_events: bool = True,
    enforce_single_writer: bool = True,
    current_agent_id: object = None,
) -> object:
    """Synchronize explicit control-plane projections, then persist the board view."""
    resolved_snapshot = _resolve_board_snapshot(snapshot)
    if enforce_single_writer:
        require_checkout_single_writer(
            getattr(resolved_snapshot.paths, 'root', None)
            or getattr(resolved_snapshot.paths, 'checkout_root', None),
            current_agent_id=current_agent_id,
        )
    awareness = sync_coordination_runtime(
        resolved_snapshot,
        paths=resolved_snapshot.paths,
        enforce_single_writer=False,
        emit_events=emit_coordination_events,
        current_agent_id=current_agent_id,
    )
    projected_snapshot = cast(
        ControlPlaneSnapshot,
        _snapshot_with_awareness(resolved_snapshot, awareness),
    )
    if int_value(awareness.get('_coordination_lifecycle_events_emitted'), default=0) > 0:
        projected_snapshot = resolve_control_plane_snapshot(paths=projected_snapshot.paths)
    sync_board(
        snapshot=projected_snapshot,
        enforce_single_writer=enforce_single_writer,
        current_agent_id=current_agent_id,
    )
    return projected_snapshot


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_board_snapshot(snapshot: object) -> ControlPlaneSnapshot:
    """Return the canonical board snapshot."""
    if snapshot is None:
        return resolve_control_plane_snapshot()
    return cast(ControlPlaneSnapshot, snapshot)


def _board_intro_lines(snapshot: ControlPlaneSnapshot) -> List[str]:
    """Return the board header and control-plane summary lines."""
    execution_mode = snapshot.execution_mode
    projection_counts = snapshot.projection_counts
    lines = [
        '# Agent Board (control-plane)',
        'Last updated: {} UTC'.format(now_ts().replace('Z', '')),
        'Execution mode: {}'.format(execution_mode.get('summary') or 'unknown'),
        _authority_provider_line(execution_mode),
    ]
    execution_warnings = _execution_mode_warnings(execution_mode)
    if execution_warnings:
        lines.append('Execution warnings: {}'.format('; '.join(execution_warnings)))
    projection_summary = ', '.join(
        [f'{state}={projection_counts[state]}' for state in STATE_PROJECTION_ORDER]
    )
    lines.append(f'State projection: {projection_summary}')
    lines.extend(_coordination_awareness_lines(snapshot))
    return lines


def _authority_provider_line(execution_mode: Dict[str, object]) -> str:
    """Return the authority provider summary line."""
    provider_status = execution_mode.get('provider_status')
    provider_status_dict = mapping_or_empty(provider_status)
    return 'Authority provider: {} (locked={}, ready={})'.format(
        execution_mode.get('authority_plane') or 'unknown',
        'yes' if provider_status_dict.get('control_plane_locked') else 'no',
        'yes' if provider_status_dict.get('ready') else 'no',
    )


def _coordination_awareness_lines(snapshot: ControlPlaneSnapshot) -> List[str]:
    """Return coordination awareness summary lines."""
    awareness_summary = mapping_or_empty(snapshot.awareness.get('summary'))
    coordination_actions = mapping_sequence(snapshot.awareness.get('coordination_actions'))
    lines = [
        (
            'Coordination awareness: tracked-agents={}, active={}, unread={}, '
            'handoffs={}, closeout-gaps={}, break-glass={}, conflicts={}, '
            'observation-gaps={}, stalled-gaps={}, sync-edges={}, '
            'blocking-actions={}, priority-actions={}, acked-actions={}, '
            'claimed-actions={}, reclaimable-actions={}, escalated-actions={}'
        ).format(
            awareness_summary.get('tracked_agents') or 0,
            awareness_summary.get('active_agents') or 0,
            awareness_summary.get('agents_with_unread') or 0,
            awareness_summary.get('pending_handoffs') or 0,
            awareness_summary.get('pending_closeout_gaps') or 0,
            awareness_summary.get('active_break_glass_tasks') or 0,
            awareness_summary.get('pending_conflicts') or 0,
            awareness_summary.get('pending_observation_gaps') or 0,
            awareness_summary.get('stalled_observation_gaps') or 0,
            awareness_summary.get('sync_targets') or 0,
            len(
                [
                    action
                    for action in coordination_actions
                    if str(action.get('severity') or '').strip() == 'blocking'
                ]
            ),
            len(coordination_actions),
            awareness_summary.get('acked_coordination_actions') or 0,
            awareness_summary.get('claimed_coordination_actions') or 0,
            awareness_summary.get('reclaimable_coordination_actions') or 0,
            awareness_summary.get('escalated_coordination_actions') or 0,
        )
    ]
    awareness_warnings = string_sequence(snapshot.awareness.get('warnings'))
    if awareness_warnings:
        lines.append('Coordination warnings: {}'.format('; '.join(awareness_warnings[:3])))
    return lines


def _active_agents_section_lines(
    snapshot: ControlPlaneSnapshot,
    *,
    heartbeats: List[Dict[str, object]],
    directive: Dict[str, object],
) -> List[str]:
    """Return the active-agents section lines."""
    if not heartbeats:
        return []
    lines = ['', '## Active Agents']
    for heartbeat in heartbeats:
        lines.append(_active_agent_line(snapshot, heartbeat, directive=directive))
    return lines


def _active_agent_line(
    snapshot: ControlPlaneSnapshot,
    heartbeat: Dict[str, object],
    *,
    directive: Dict[str, object],
) -> str:
    """Render one active-agent line."""
    age = int_value(heartbeat.get('age_seconds'), default=0)
    status = 'active'
    if age > STALE_AGENT_WARNING_SECONDS:
        status = f'stale (age={age}s)'
    directive_status = _directive_agent_status(heartbeat, directive)
    agent_id = str(heartbeat.get('agent_id') or 'unknown')
    line = '- **{}** [pid={}, {}]: status={}, kind={}, directive={}'.format(
        agent_id,
        heartbeat.get('pid', '-'),
        heartbeat.get('stage', 'unknown'),
        status,
        heartbeat.get('kind', 'unknown'),
        directive_status,
    )
    awareness_meta = heartbeat_awareness_meta(snapshot.awareness, agent_id)
    if awareness_meta:
        line += ', {}'.format(', '.join(awareness_meta))
    return line


def _coordination_section_lines(snapshot: ControlPlaneSnapshot) -> List[str]:
    """Return the coordination section lines."""
    return [
        '',
        '## Coordination Radar',
        *render_coordination_radar(snapshot.awareness),
        '',
        '## Coordination Priorities',
        *render_coordination_priorities(
            snapshot.awareness,
            pair_label_min_agent_count=COORDINATION_PAIR_LABEL_MIN_AGENT_COUNT,
            preview_limit=COORDINATION_PRIORITY_PREVIEW_LIMIT,
        ),
        '',
        '## Coordination Edges',
        *render_coordination_edges(
            snapshot.awareness,
            pair_label_min_agent_count=COORDINATION_PAIR_LABEL_MIN_AGENT_COUNT,
            preview_limit=COORDINATION_EDGE_PREVIEW_LIMIT,
        ),
        '',
        '## Recent Coordination Events',
        *render_recent_coordination_events(snapshot.awareness),
    ]


def _board_tail_lines(
    snapshot: ControlPlaneSnapshot, *, heartbeats: List[Dict[str, object]]
) -> List[str]:
    """Return the board footer lines."""
    untracked = [
        lease for task_id, lease in snapshot.leases.items() if task_id not in snapshot.tasks
    ]
    lines = ['', '## Agents', *_render_agents(heartbeats), '', '## Notes']
    if untracked:
        lines.append(
            '- Untracked leases detected: {}'.format(
                ', '.join(
                    sorted(
                        [
                            str(lease.get('task_id') or task_id)
                            for task_id, lease in snapshot.leases.items()
                            if task_id not in snapshot.tasks
                        ]
                    )
                )
            )
        )
    lines.extend(_render_notes(snapshot.notes))
    return lines


def _render_board_lines(snapshot: ControlPlaneSnapshot) -> List[str]:
    """Return the rendered board lines for one control-plane snapshot."""
    heartbeats = mapping_sequence(snapshot.heartbeats)
    lines = _board_intro_lines(snapshot)
    lines.extend(convergence_board_lines(getattr(snapshot, 'convergence', {})))
    directive = load_runtime_directive(paths=snapshot.paths)
    if directive:
        lines.extend(_render_directive_summary(directive, snapshot.tasks, heartbeats))
    lines.extend(_active_agents_section_lines(snapshot, heartbeats=heartbeats, directive=directive))
    lines.extend(_coordination_section_lines(snapshot))
    lines.extend(_status_section_lines(snapshot))
    lines.extend(_board_tail_lines(snapshot, heartbeats=heartbeats))
    return lines


def _render_notes(notes: List[Dict[str, Any]]) -> List[str]:
    """Render the notes footer section."""
    if not notes:
        return ['- (empty)']
    tail = notes[-5:]
    lines: List[str] = []
    for note in tail:
        ts = note.get('ts') or ''
        agent = note.get('agent') or 'unknown'
        task_id = note.get('task_id')
        message = note.get('message') or ''
        kind = str(note.get('kind') or '').strip()
        refs = string_sequence(note.get('refs'))
        related_task_ids = string_sequence(note.get('related_task_ids'))
        prefix = f'[{task_id}] ' if task_id else ''
        suffix: List[str] = []
        if kind and kind != 'note':
            suffix.append(f'kind={kind}')
        if related_task_ids:
            suffix.append('related={}'.format(', '.join([str(item) for item in related_task_ids])))
        if refs:
            suffix.append('refs={}'.format(', '.join([str(item) for item in refs])))
        line = f'- {ts} {agent} {prefix}{message}'.strip()
        if suffix:
            line += ' ({})'.format('; '.join(suffix))
        lines.append(line)
    return lines


def _snapshot_with_awareness(snapshot: object, awareness: Dict[str, object]) -> object:
    """Return one snapshot-like object with updated awareness payload."""
    replace = getattr(snapshot, '_replace', None)
    if callable(replace):
        return replace(awareness=awareness)
    if has(snapshot.__class__):
        return evolve(snapshot, awareness=awareness)
    if isinstance(snapshot, dict):
        payload = dict(snapshot)
        payload['awareness'] = awareness
        return RuntimeNamespace(**payload)
    payload = dict(vars(snapshot))
    payload['awareness'] = awareness
    return RuntimeNamespace(**payload)


def _render_directive_summary(
    directive: Dict[str, object],
    tasks: Dict[str, Dict[str, Any]],
    heartbeats: List[Dict[str, object]],
) -> List[str]:
    """Render the active directive summary block."""
    lines: List[str] = []
    summary = summarize_directive_compliance(directive, tasks, heartbeats)
    end_state = mapping_or_empty(summary.get('end_state'))
    compliance = mapping_or_empty(summary.get('compliance'))
    runtime_projection = mapping_or_empty(directive.get('runtime_projection'))
    coordination_policy = mapping_or_empty(runtime_projection.get('coordination_policy'))
    public_entrypoint = str(end_state.get('public_entrypoint') or '').strip() or 'unknown'
    registry_path = str(end_state.get('command_registry_path') or '').strip() or 'unknown'
    projection_roots = string_sequence(end_state.get('projection_only_roots'))
    noncanonical_aliases = bool(end_state.get('noncanonical_aliases'))

    lines.append('')
    lines.append(
        'Active directive: {}@r{} [{}]'.format(
            summary.get('directive_id') or 'unknown',
            summary.get('revision') or 0,
            summary.get('status') or 'unknown',
        )
    )
    lines.append(
        'Directive end-state: public={}, registry={}, projection-only={}, aliases={}'.format(
            public_entrypoint,
            registry_path,
            preview_tokens(projection_roots, overflow='ellipsis') if projection_roots else '(none)',
            'allowed' if noncanonical_aliases else 'forbidden',
        )
    )
    lines.append(
        'Directive compliance: agents={}/{} acknowledged, tasks={}/{} aligned'.format(
            compliance.get('acknowledged_agents') or 0,
            compliance.get('total_agents') or 0,
            compliance.get('aligned_tasks') or 0,
            compliance.get('governed_tasks') or 0,
        )
    )
    if coordination_policy:
        lines.append(
            'Directive coordination policy: blocking-escalation={}s, claim-progress={}s'.format(
                _directive_policy_seconds(coordination_policy.get('blocking_escalation_seconds')),
                _directive_policy_seconds(
                    coordination_policy.get('claim_progress_timeout_seconds')
                ),
            )
        )
    drifts: List[str] = []
    task_drift = [
        '{}({})'.format(
            str(item.get('task_id') or 'unknown'),
            preview_tokens(string_sequence(item.get('missing')), overflow='ellipsis'),
        )
        for item in mapping_sequence(summary.get('task_drift'))
    ]
    if task_drift:
        drifts.append('tasks={}'.format(', '.join(task_drift)))
    agent_drift = [
        '{}(r{}->{})'.format(
            str(item.get('agent_id') or 'unknown'),
            int_value(item.get('current_revision'), default=0),
            int_value(item.get('expected_revision'), default=0),
        )
        for item in mapping_sequence(summary.get('agent_drift'))
    ]
    if agent_drift:
        drifts.append('agents={}'.format(', '.join(agent_drift)))
    if drifts:
        lines.append('Directive drift: {}'.format('; '.join(drifts)))
    return lines


def _directive_policy_seconds(value: object) -> int:
    """Normalize one directive policy duration to a positive integer."""
    normalized = int_value(value, default=0)
    return normalized if normalized > 0 else 0


def _execution_mode_warnings(execution_mode: Dict[str, object]) -> List[str]:
    """Return normalized execution-mode warning strings."""
    return [item for item in string_sequence(execution_mode.get('warnings')) if item.strip()]


def _directive_agent_status(heartbeat: Dict[str, object], directive: Dict[str, object]) -> str:
    """Return one directive-ack summary token for a heartbeat row."""
    if not directive:
        return 'n/a'
    ack = evaluate_agent_directive_ack(heartbeat, directive)
    if ack.get('acknowledged'):
        return 'ack'
    current_revision = ack.get('current_revision') or 0
    expected_revision = ack.get('expected_revision') or 0
    return f'drift(r{current_revision}->{expected_revision})'


def _render_agents(heartbeats: List[Dict[str, object]]) -> List[str]:
    """Render the compact agents footer section."""
    if not heartbeats:
        return ['- (empty)']
    lines: List[str] = []
    for heartbeat in heartbeats:
        agent_id = heartbeat.get('agent_id') or 'unknown'
        meta = _agent_meta(heartbeat)
        line = f'- {agent_id}'
        if meta:
            line += ' ({})'.format(', '.join(meta))
        lines.append(line)
    return lines


def _agent_meta(heartbeat: Dict[str, object]) -> List[str]:
    """Return rendered metadata fragments for one heartbeat row."""
    meta: List[str] = []
    checkout_metadata = canonical_checkout_metadata(heartbeat)
    provider = heartbeat.get('provider')
    if provider:
        meta.append(f'provider: {provider}')
    model = heartbeat.get('model')
    if model:
        meta.append(f'model: {model}')
    capabilities = heartbeat.get('capabilities')
    if capabilities:
        meta.append(f'caps: {capabilities}')
    checkout_root = checkout_metadata['checkout_root']
    if checkout_root:
        meta.append(
            'checkout: {}'.format(
                _checkout_summary(
                    checkout_metadata['checkout_kind'],
                    checkout_root,
                    checkout_metadata['checkout_branch'],
                )
            )
        )
    age_seconds = heartbeat.get('age_seconds')
    if isinstance(age_seconds, int):
        meta.append(f'age: {max(0, int(age_seconds / 60))}m')
    host = heartbeat.get('host')
    if host:
        meta.append(f'host: {host}')
    pid = heartbeat.get('pid')
    if pid:
        meta.append(f'pid: {pid}')
    return meta
