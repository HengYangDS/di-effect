"""Runtime for control-plane focus recommendation.

Responsibility: execute focus selection, observation gating, and optional lease flow.
Usage: called from ``diagnostics.py`` with explicit dependency injection.
Boundary: focus-only orchestration; diagnostics report assembly stays on the public command surface.
"""

# ============================================================================
# Imports
# ============================================================================

from inspect import Parameter
from inspect import signature
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_focus_with_deps(
    args: RuntimeNamespace, *, snapshot: DynamicValue, deps: RuntimeNamespace
) -> int:
    """Recommend the next task and optionally acquire its lease."""
    state = _build_focus_state(args, snapshot, deps=deps)
    force_note_error = _focus_force_note_error(args, force_note=state.force_note)
    if force_note_error:
        return deps.fail(force_note_error)
    empty_message = _prepare_focus_candidate(args, state, deps=deps)
    if empty_message is not None:
        return _emit_empty_focus_result(
            message=empty_message,
            state=state,
            deps=deps,
        )
    observation_gate = _apply_focus_observation_gate(args, state, deps=deps)
    if observation_gate.get('blocked'):
        return _emit_blocked_focus_result(
            state,
            observation_gate=observation_gate,
            deps=deps,
        )
    convergence_gate = deps.focus_convergence_gate(
        state.convergence,
        task_id=state.candidate_task_id,
    )
    if convergence_gate.get('blocked'):
        return _emit_blocked_focus_result(
            state,
            observation_gate=convergence_gate,
            deps=deps,
        )
    state.coordination_actions = deps.focus_coordination_actions(
        state.awareness,
        agent_id=state.agent_id,
        task_id=state.candidate_task_id,
    )
    if state.json_output:
        state.payload = _build_focus_json_payload(state, deps=deps)
    else:
        _emit_focus_human_report(args, state, deps=deps)
    return _finalize_focus_result(args, state, deps=deps)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_focus_state(
    args: RuntimeNamespace,
    snapshot: DynamicValue,
    *,
    deps: RuntimeNamespace,
) -> RuntimeNamespace:
    """Return stable focus command state for selection and rendering."""
    agent_id = str(deps.get_agent_id(args) or '').strip()
    awareness = deps.output_awareness(snapshot, agent_id=agent_id)
    json_lines = bool(getattr(args, 'json_lines', False))
    force_note = deps.force_note_option(getattr(args, 'force_note', ''))
    if json_lines:
        args.json = True
    return RuntimeNamespace(
        snapshot=snapshot,
        agent_id=agent_id,
        awareness=awareness,
        agent_view=deps.selected_agent_view(awareness, agent_id),
        json_output=bool(getattr(args, 'json', False)),
        json_lines=json_lines,
        force_note=force_note,
        convergence=getattr(snapshot, 'convergence', {}),
        convergence_remediation=deps.convergence_remediation(getattr(snapshot, 'convergence', {})),
        warnings=deps.focus_warnings(snapshot, awareness=awareness, agent_id=agent_id),
        tasks=snapshot.tasks,
        leases=snapshot.leases,
        events=snapshot.events,
        candidate=None,
        candidate_task_id='',
        coordination_actions=[],
        payload=None,
    )


def _prepare_focus_candidate(
    args: RuntimeNamespace,
    state: RuntimeNamespace,
    *,
    deps: RuntimeNamespace,
) -> Optional[str]:
    """Populate focus candidate state or return one empty-result message."""
    if not state.tasks:
        return 'No tasks available.'
    score_config = deps.load_score_config(args.score_config)
    candidate = _select_candidate(
        deps.select_candidate,
        state.tasks,
        state.leases,
        include_stale=args.include_stale,
        avoid_overlap=args.avoid_overlap,
        score_config=score_config,
        task_executions=getattr(state.snapshot, 'task_executions', {}),
        root=getattr(getattr(state.snapshot, 'paths', None), 'root', None),
        handoffs_dir=getattr(getattr(state.snapshot, 'paths', None), 'handoffs_dir', None),
    )
    state.candidate = deps.prioritize_focus_candidate(
        candidate,
        snapshot=state.snapshot,
        awareness=state.awareness,
        tasks=state.tasks,
        leases=state.leases,
        include_stale=args.include_stale,
        avoid_overlap=args.avoid_overlap,
        score_config=score_config,
        agent_id=state.agent_id,
    )
    if not state.candidate:
        return 'No eligible tasks found.'
    state.candidate_task_id = str(state.candidate.get('task_id') or '').strip()
    return None


def _select_candidate(
    select_candidate_fn: Callable[..., Optional[Dict[str, object]]],
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    *,
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
    task_executions: Optional[Dict[str, Dict[str, object]]],
    root: Optional[Path],
    handoffs_dir: Optional[Path],
) -> Optional[Dict[str, object]]:
    """Call the injected select-candidate function with snapshot execution facts when supported."""
    kwargs: Dict[str, object] = {
        'include_stale': include_stale,
        'avoid_overlap': avoid_overlap,
        'score_config': score_config,
    }
    if _supports_select_candidate_kwarg(select_candidate_fn, 'task_executions') and isinstance(
        task_executions, dict
    ):
        kwargs['task_executions'] = task_executions
    if _supports_select_candidate_kwarg(select_candidate_fn, 'root') and root is not None:
        kwargs['root'] = root
    if (
        _supports_select_candidate_kwarg(select_candidate_fn, 'handoffs_dir')
        and handoffs_dir is not None
    ):
        kwargs['handoffs_dir'] = handoffs_dir
    return select_candidate_fn(tasks, leases, **kwargs)


def _supports_select_candidate_kwarg(
    select_candidate_fn: Callable[..., object], kwarg_name: str
) -> bool:
    """Return whether one injected select-candidate callable accepts one keyword."""
    try:
        params = signature(select_candidate_fn).parameters
    except (TypeError, ValueError):
        return False
    if kwarg_name in params:
        return True
    return any(param.kind == Parameter.VAR_KEYWORD for param in params.values())


def _apply_focus_observation_gate(
    args: RuntimeNamespace,
    state: RuntimeNamespace,
    *,
    deps: RuntimeNamespace,
) -> Dict[str, object]:
    """Refresh awareness through the observation gate and return the gate payload."""
    if not state.agent_id or not state.candidate_task_id:
        return {
            'blocked': False,
            'awareness': state.awareness,
            'agent_view': state.agent_view,
        }
    observation_gate = deps.resolve_agent_observation_gate(
        state.snapshot,
        state.agent_id,
        action_label=f'focus recommendation for task {state.candidate_task_id}',
        coordination_task_ids=[state.candidate_task_id],
        force=bool(getattr(args, 'force', False)),
        require_current_heartbeat=bool(getattr(args, 'lease', False)),
        project_awareness_fn=deps.project_agent_awareness,
    )
    state.awareness = observation_gate['awareness']
    state.agent_view = observation_gate['agent_view']
    state.warnings = deps.focus_warnings(
        state.snapshot,
        awareness=state.awareness,
        agent_id=state.agent_id,
    )
    return observation_gate


def _emit_blocked_focus_result(
    state: RuntimeNamespace,
    *,
    observation_gate: Dict[str, object],
    deps: RuntimeNamespace,
) -> int:
    """Emit one structured or human blocked-focus result."""
    message = str(observation_gate.get('message') or observation_gate.get('error') or '').strip()
    if state.json_output:
        awareness_payload = deps.gated_awareness_payload(
            state.awareness,
            agent_id=state.agent_id,
            agent_view=observation_gate.get('agent_view'),
        )
        deps.emit_json(
            {
                'task_id': state.candidate_task_id,
                'available': False,
                'leased': False,
                'blocked': True,
                'coordination_priority_override': bool(
                    (state.candidate or {}).get('coordination_priority_override')
                ),
                'coordination_priority_kinds': list(
                    (state.candidate or {}).get('coordination_priority_kinds') or []
                ),
                'closeout_plan': dict((state.candidate or {}).get('closeout_plan') or {}),
                'action': observation_gate.get('action'),
                'status': observation_gate.get('status'),
                'message': message,
                'blocking_reasons': list_tokens(observation_gate.get('blocking_reasons')),
                'remediation': _merge_remediation(
                    observation_gate.get('remediation'),
                    state.convergence_remediation,
                ),
                'execution_mode': state.snapshot.execution_mode,
                'convergence': state.convergence,
                'sync_state': deps.sync_state_payload(
                    state.snapshot,
                    awareness=state.awareness,
                    agent_id=state.agent_id,
                ),
                'warnings': state.warnings,
                'coordination_actions': [],
                'awareness': awareness_payload,
            },
            json_lines=state.json_lines,
        )
        return 1
    return deps.fail(message)


def _build_focus_json_payload(
    state: RuntimeNamespace, *, deps: RuntimeNamespace
) -> Dict[str, object]:
    """Return the JSON payload for one resolved focus candidate."""
    projection = deps.build_state_projection(state.tasks, state.leases, state.events)
    task_projection = projection.get(state.candidate['task_id']) or {}
    payload = dict(state.candidate)
    payload['available'] = True
    payload['leased'] = False
    payload['execution_mode'] = state.snapshot.execution_mode
    payload['convergence'] = state.convergence
    payload['sync_state'] = deps.sync_state_payload(
        state.snapshot,
        awareness=state.awareness,
        agent_id=state.agent_id,
    )
    payload['remediation'] = list(state.convergence_remediation)
    payload['warnings'] = state.warnings
    payload['coordination_actions'] = state.coordination_actions
    payload['state_projection'] = {
        'task': task_projection,
        'summary': deps.state_projection_counts(projection),
    }
    payload['awareness'] = deps.diagnostic_awareness_payload(
        state.awareness,
        agent_id=state.agent_id,
    )
    return payload


def _emit_focus_human_report(
    args: RuntimeNamespace,
    state: RuntimeNamespace,
    *,
    deps: RuntimeNamespace,
) -> None:
    """Emit the human-readable focus recommendation report."""
    sections = deps.focus_report_sections(
        state.candidate,
        summary=_focus_candidate_summary(state.candidate, state.coordination_actions, deps=deps),
        explain=bool(args.explain),
        awareness=state.awareness,
        agent_id=state.agent_id,
        agent_view=state.agent_view,
    )
    deps.emit_report(
        deps.render_report_payload('Recommended Task', sections),
        report_type='recommended_task',
        report_title='Recommended Task',
        report_sections=sections,
    )


def _focus_candidate_summary(
    candidate: Dict[str, object],
    coordination_actions: List[Dict[str, object]],
    *,
    deps: RuntimeNamespace,
) -> str:
    """Return the human summary line for one focus recommendation."""
    summary = 'score {}'.format(candidate['score'])
    overlap_summary = _focus_overlap_summary(candidate, deps=deps)
    if overlap_summary:
        summary = f'{summary}; {overlap_summary}'
    coordination_summary = deps.focus_coordination_summary(
        coordination_actions,
        overridden=bool(candidate.get('coordination_priority_override')),
        priority_kinds=_focus_priority_kinds(candidate),
    )
    if coordination_summary:
        summary = f'{summary}; {coordination_summary}'
    return summary


def _focus_overlap_summary(candidate: Dict[str, object], *, deps: RuntimeNamespace) -> str:
    """Return one overlap summary fragment for the focus recommendation."""
    overlap_kinds = (
        ('overlap', candidate.get('blocked_overlap') or []),
        ('shared overlap', candidate.get('shared_overlap') or []),
        ('overlap', candidate.get('overlap') or []),
    )
    for label, items in overlap_kinds:
        preview = _focus_overlap_preview(items, deps=deps)
        if preview:
            return f'{label}: {preview}'
    return ''


def _focus_overlap_preview(items: object, *, deps: RuntimeNamespace) -> str:
    """Return one bounded overlap preview string."""
    tokens = list_tokens(items)
    if not tokens:
        return ''
    preview = ', '.join(tokens[: deps.overlap_preview_limit])
    if len(tokens) > deps.overlap_preview_limit:
        preview = f'{preview}, ...'
    return preview


def _focus_priority_kinds(candidate: Dict[str, object]) -> List[str]:
    """Return normalized coordination priority kinds for one candidate."""
    return [
        str(item).strip()
        for item in list_tokens(candidate.get('coordination_priority_kinds'))
        if str(item).strip()
    ]


def _finalize_focus_result(
    args: RuntimeNamespace,
    state: RuntimeNamespace,
    *,
    deps: RuntimeNamespace,
) -> int:
    """Emit final JSON and optionally lease the selected task."""
    if not bool(getattr(args, 'lease', False)):
        if state.json_output:
            deps.emit_json(state.payload, json_lines=state.json_lines)
        return 0
    lease_error = _focus_lease_error(args, state, deps=deps)
    if lease_error:
        return deps.fail(lease_error)
    result = deps.run_lease_acquire(
        RuntimeNamespace(
            task_id=state.candidate['task_id'],
            ttl_minutes=args.ttl_minutes,
            force=args.force,
            force_note=state.force_note,
            agent=state.agent_id,
            sync_files=False,
            bootstrap_worktree=True,
        )
    )
    if state.json_output:
        state.payload['leased'] = result == 0
        deps.emit_json(state.payload, json_lines=state.json_lines)
    return result


def _focus_lease_error(
    args: RuntimeNamespace,
    state: RuntimeNamespace,
    *,
    deps: RuntimeNamespace,
) -> str:
    """Return one lease precondition error, if any."""
    if not state.agent_id:
        return deps.agent_id_required_message
    if state.candidate['stale'] and not args.force:
        return 'Recommended task has a stale lease. Use --force to take over.'
    return ''


def _focus_force_note_error(args: RuntimeNamespace, *, force_note: str) -> str:
    """Return one validation error for the focus lease force-note contract."""
    if force_note and not bool(getattr(args, 'lease', False)):
        return '--force-note only applies when --lease is set.'
    if not bool(getattr(args, 'lease', False)):
        return ''
    if force_note and not bool(getattr(args, 'force', False)):
        return '--force-note requires --force.'
    if bool(getattr(args, 'force', False)) and not force_note:
        return (
            'Focus lease acquisition with --force requires --force-note explaining why this '
            'break-glass takeover is necessary now.'
        )
    return ''


def _emit_empty_focus_result(
    *,
    message: str,
    state: RuntimeNamespace,
    deps: RuntimeNamespace,
) -> int:
    """Emit one stable focus result when no candidate is available."""
    if state.json_output:
        deps.emit_json(
            {
                'task_id': '',
                'available': False,
                'leased': False,
                'message': message,
                'execution_mode': state.snapshot.execution_mode,
                'convergence': state.convergence,
                'sync_state': deps.sync_state_payload(
                    state.snapshot,
                    awareness=state.awareness,
                    agent_id=state.agent_id,
                ),
                'remediation': list(state.convergence_remediation),
                'warnings': state.warnings,
                'coordination_actions': [],
                'awareness': deps.diagnostic_awareness_payload(
                    state.awareness,
                    agent_id=state.agent_id,
                ),
            },
            json_lines=state.json_lines,
        )
        return 1
    sections = [deps.section_payload('Result', body=[message])]
    deps.emit_report(
        deps.render_report_payload('Recommended Task', sections),
        report_type='recommended_task',
        report_title='Recommended Task',
        report_sections=sections,
    )
    return 1


def _merge_remediation(*groups: object) -> List[Dict[str, object]]:
    """Return one de-duplicated remediation list preserving source order."""
    merged: List[Dict[str, object]] = []
    seen = set()
    for group in groups:
        if not isinstance(group, list):
            continue
        for raw_item in group:
            if not isinstance(raw_item, dict):
                continue
            item = dict(raw_item)
            key = (
                str(item.get('tool') or '').strip(),
                str(item.get('kind') or '').strip(),
                str(item.get('severity') or '').strip(),
                str(item.get('command') or '').strip(),
                tuple(list_tokens(item.get('task_ids'))),
                tuple(list_tokens(item.get('refs'))),
                tuple(list_tokens(item.get('clients'))),
                tuple(list_tokens(item.get('targets'))),
                str(item.get('message') or '').strip(),
                bool(item.get('silent')),
            )
            if key in seen:
                continue
            seen.add(key)
            merged.append(item)
    return merged
