"""Control-plane diagnostics commands.

Responsibility: Produce diagnostic summaries and focus recommendations for control-plane.
Usage: Call run_doctor() or run_focus() from CLI wiring.
Boundary: Pure diagnostics/read selection; `--lease` delegates mutation to lease commands.
"""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from di_effect_cli.agents.commands.lease.leases import run_lease_acquire
from di_effect_cli.agents.commands.operations._diagnostic_focus import _focus_coordination_actions
from di_effect_cli.agents.commands.operations._diagnostic_focus import _focus_coordination_summary
from di_effect_cli.agents.commands.operations._diagnostic_focus import _prioritize_focus_candidate
from di_effect_cli.agents.commands.operations._focus_runtime import _run_focus
from di_effect_cli.agents.commands.operations.observation import resolve_agent_observation_gate
from di_effect_cli.agents.core.config import load_score_config
from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.constants import OVERLAP_PREVIEW_LIMIT
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.validation import force_note_option
from di_effect_cli.agents.io.output import emit_json
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.state.analysis.control_plane_snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.agents.state.analysis.score import StateAnalysis
from di_effect_cli.agents.state.analysis.score import analyze_state
from di_effect_cli.agents.state.analysis.score import select_candidate
from di_effect_cli.agents.state.analysis.task_states import build_state_projection
from di_effect_cli.agents.state.analysis.task_states import state_projection_counts
from di_effect_cli.agents.state.analysis.task_states import state_projection_warnings
from di_effect_cli.agents.state.runtime.directives import load_runtime_directive
from di_effect_cli.agents.state.runtime.observation import project_agent_awareness
from di_effect_cli.agents.state.views.convergence import convergence_report_section
from di_effect_cli.agents.state.views.coordination import agent_coordination_section
from di_effect_cli.agents.state.views.coordination import coordination_awareness_section
from di_effect_cli.agents.state.views.coordination import coordination_edges_section
from di_effect_cli.agents.state.views.coordination import coordination_priority_section
from di_effect_cli.agents.state.views.coordination import recent_coordination_section
from di_effect_cli.agents.state.views.coordination_selection import selected_agent_view
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.repo.control_plane.directives import summarize_directive_compliance

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'prioritize_focus_candidate',
    'run_doctor',
    'run_focus',
]

# ============================================================================
# Types and Constants
# ============================================================================

_COMMAND_PREVIEW_LIMIT = 2

# ============================================================================
# Public API
# ============================================================================


def run_doctor(args: SimpleNamespace) -> int:
    """Emit control-plane diagnostic summary output.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    snapshot = resolve_control_plane_snapshot()
    agent_id = str(get_agent_id(args) or '').strip()
    awareness = _output_awareness(snapshot, agent_id=agent_id)
    analysis = analyze_state(snapshot.tasks, snapshot.leases)
    directive_summary = summarize_directive_compliance(
        load_runtime_directive(paths=snapshot.paths),
        snapshot.tasks,
        snapshot.heartbeats,
    )
    execution_warnings = _execution_mode_warnings(snapshot.execution_mode)
    warnings = _dedupe_lines(
        analysis['warnings']
        + state_projection_warnings(snapshot.tasks, snapshot.projection)
        + list(awareness.get('warnings') or [])
        + execution_warnings
        + list(getattr(snapshot, 'convergence', {}).get('warnings') or [])
    )
    json_lines = getattr(args, 'json_lines', False)
    if json_lines:
        args.json = True
    if args.json:
        payload = {
            'summary': {
                'total': sum(snapshot.status_counts.values()),
                'now': snapshot.status_counts['now'],
                'next': snapshot.status_counts['next'],
                'blocked': snapshot.status_counts['blocked'],
                'done': snapshot.status_counts['done'],
                'leases': len(snapshot.leases),
                'stale_leases': len([c for c in snapshot.leases.values() if c.get('stale')]),
                'state_projection': snapshot.projection_counts,
                'awareness': awareness.get('summary') or {},
            },
            'execution_mode': snapshot.execution_mode,
            'convergence': getattr(snapshot, 'convergence', {}),
            'directive': directive_summary or None,
            'awareness': _diagnostic_awareness_payload(
                awareness,
                agent_id=agent_id,
            ),
            'warnings': warnings,
            'suggestions': analysis['suggestions'],
        }
        emit_json(payload, json_lines=json_lines)
        return 0

    sections = _doctor_report_sections(
        snapshot.status_counts,
        snapshot.leases,
        snapshot.projection_counts,
        warnings,
        analysis,
        snapshot.execution_mode,
        getattr(snapshot, 'convergence', {}),
        directive_summary,
        awareness,
        agent_id=agent_id,
    )
    emit_report(
        render_report_payload('Control Plane Diagnostics', sections),
        report_type='control_plane_diagnostics',
        report_title='Control Plane Diagnostics',
        report_sections=sections,
    )
    return 0
def run_focus(args: SimpleNamespace) -> int:
    """Recommend the next control-plane task and optionally acquire its lease.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    return _run_focus(
        args,
        snapshot=resolve_control_plane_snapshot(),
        deps=_focus_runtime_deps(),
    )
def prioritize_focus_candidate(
    candidate: Dict[str, object],
    *,
    snapshot: Optional[object] = None,
    awareness: Dict[str, object],
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
    agent_id: str,
) -> Dict[str, object]:
    """Apply coordination-priority overrides before returning one focus candidate."""
    return _prioritize_focus_candidate(
        candidate,
        snapshot=snapshot,
        awareness=awareness,
        tasks=tasks,
        leases=leases,
        include_stale=include_stale,
        avoid_overlap=avoid_overlap,
        score_config=score_config,
        agent_id=agent_id,
        select_candidate_fn=select_candidate,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _focus_runtime_deps() -> object:
    """Return the injected dependency surface for the focus runtime."""
    return SimpleNamespace(
        agent_id_required_message=AGENT_ID_REQUIRED_MESSAGE,
        build_state_projection=build_state_projection,
        diagnostic_awareness_payload=_diagnostic_awareness_payload,
        emit_json=emit_json,
        emit_report=emit_report,
        fail=fail,
        focus_coordination_actions=_focus_coordination_actions,
        focus_coordination_summary=_focus_coordination_summary,
        focus_report_sections=_focus_report_sections,
        focus_warnings=_focus_warnings,
        force_note_option=force_note_option,
        get_agent_id=get_agent_id,
        load_score_config=load_score_config,
        output_awareness=_output_awareness,
        overlap_preview_limit=OVERLAP_PREVIEW_LIMIT,
        prioritize_focus_candidate=prioritize_focus_candidate,
        project_agent_awareness=project_agent_awareness,
        render_report_payload=render_report_payload,
        resolve_agent_observation_gate=resolve_agent_observation_gate,
        run_lease_acquire=run_lease_acquire,
        section_payload=section_payload,
        select_candidate=select_candidate,
        selected_agent_view=selected_agent_view,
        state_projection_counts=state_projection_counts,
    )
def _dedupe_lines(lines: List[str]) -> List[str]:
    unique: List[str] = []
    seen = set()
    for line in lines:
        text = str(line)
        if text in seen:
            continue
        unique.append(text)
        seen.add(text)
    return unique
def _output_awareness(snapshot: object, *, agent_id: str) -> Dict[str, object]:
    awareness = getattr(snapshot, 'awareness', {})
    awareness = awareness if isinstance(awareness, dict) else {}
    if not agent_id:
        return awareness
    observation_gate = resolve_agent_observation_gate(
        snapshot,
        agent_id,
        action_label='diagnostic visibility for {0}'.format(agent_id),
        force=True,
        require_current_heartbeat=True,
        project_awareness_fn=project_agent_awareness,
    )
    payload = observation_gate.get('awareness')
    return payload if isinstance(payload, dict) else awareness
def _doctor_report_sections(
    counts: Dict[str, int],
    leases: Dict[str, Dict[str, object]],
    projection_counts: Dict[str, int],
    warnings: List[str],
    analysis: StateAnalysis,
    execution_mode: Dict[str, object],
    convergence: Dict[str, object],
    directive_summary: Dict[str, object],
    awareness: Dict[str, object],
    *,
    agent_id: str,
) -> List[dict]:
    provider_status = execution_mode.get('provider_status')
    provider_status_dict = provider_status if isinstance(provider_status, dict) else {}
    execution_warnings = _execution_mode_warnings(execution_mode)
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Tasks', sum(counts.values())),
                ('Now', counts['now']),
                ('Next', counts['next']),
                ('Blocked', counts['blocked']),
                ('Done', counts['done']),
                ('Leases', len(leases)),
                ('Stale leases', len([c for c in leases.values() if c.get('stale')])),
                (
                    'Projection',
                    ', '.join(
                        [
                            '{0}={1}'.format(name, projection_counts[name])
                            for name in projection_counts
                        ]
                    ),
                ),
            ],
        ),
        coordination_awareness_section(awareness, agent_id=agent_id),
        convergence_report_section(convergence),
        section_payload(
            'Execution Mode',
            rows=[
                ('Mode', execution_mode.get('mode')),
                ('Mutation plane', execution_mode.get('mutation_plane')),
                ('Authority plane', execution_mode.get('authority_plane')),
                ('Provider ready', provider_status_dict.get('ready')),
                ('Locked', provider_status_dict.get('control_plane_locked')),
            ],
            bullets=execution_warnings or ['(none)'],
        ),
    ]
    agent_view = selected_agent_view(awareness, agent_id)
    if agent_view:
        sections.append(agent_coordination_section(agent_view))
    sections.append(coordination_priority_section(awareness, agent_id=agent_id))
    sections.append(coordination_edges_section(awareness))
    sections.append(recent_coordination_section(awareness))
    if directive_summary:
        sections.append(_directive_report_section(directive_summary))
    sections.extend(
        [
            section_payload('Warnings', bullets=warnings[:10] or ['(none)']),
            section_payload(
                'Suggestions',
                bullets=analysis['suggestions'][:10] or ['(none)'],
            ),
        ]
    )
    return sections
def _focus_report_sections(
    candidate: Dict[str, object],
    *,
    summary: str,
    explain: bool,
    awareness: Dict[str, object],
    agent_id: str,
    agent_view: Optional[Dict[str, object]],
) -> List[dict]:
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Recommended', candidate.get('task_id')),
                ('Summary', summary),
            ],
        )
    ]
    start_section = _focus_start_contract_section(candidate)
    if start_section:
        sections.append(start_section)
    owner_wip_section = _focus_owner_wip_section(candidate)
    if owner_wip_section:
        sections.append(owner_wip_section)
    closeout_section = _focus_closeout_plan_section(candidate)
    if closeout_section:
        sections.append(closeout_section)
    if agent_view:
        sections.append(
            agent_coordination_section(
                agent_view,
                title='Coordination',
                candidate_task_id=str(candidate.get('task_id') or '').strip(),
            )
        )
    sections.append(
        coordination_priority_section(
            awareness,
            agent_id=agent_id,
            task_id=str(candidate.get('task_id') or '').strip(),
        )
    )
    sections.append(
        coordination_edges_section(
            awareness,
            agent_id=agent_id,
            task_id=str(candidate.get('task_id') or '').strip(),
        )
    )
    if explain:
        reasons_value = candidate.get('reasons')
        reasons = [str(item) for item in reasons_value] if isinstance(reasons_value, list) else []
        sections.append(
            section_payload(
                'Reasons',
                bullets=reasons or ['(none)'],
            )
        )
    return sections
def _focus_start_contract_section(candidate: Dict[str, object]) -> Optional[dict]:
    """Return one human-readable start-contract section for the selected focus candidate."""
    start_contract = candidate.get('start_contract')
    start_contract = start_contract if isinstance(start_contract, dict) else {}
    if not start_contract:
        return None
    start_gap_fields = _focus_closeout_tokens(start_contract.get('start_gap_fields'))
    if not start_gap_fields:
        return None
    rows = [('Ready', 'no')]
    owner_surface = str(start_contract.get('owner_surface') or '').strip()
    if owner_surface:
        rows.append(('Owner surface', owner_surface))
    proof_closure = str(start_contract.get('proof_closure') or '').strip()
    if proof_closure:
        rows.append(('Proof closure', proof_closure))
    integration_destination = str(start_contract.get('integration_destination') or '').strip()
    if integration_destination:
        rows.append(('Integrate to', integration_destination))
    projection_policy = str(start_contract.get('projection_policy') or '').strip()
    if projection_policy:
        rows.append(('Projection', projection_policy))
    rollback_boundary = str(start_contract.get('rollback_boundary') or '').strip()
    if rollback_boundary:
        rows.append(('Rollback', rollback_boundary))
    bullets = [
        'Missing start-contract fields: {0}'.format(', '.join(start_gap_fields)),
    ]
    file_manifest = _focus_closeout_tokens(start_contract.get('file_manifest'))
    if file_manifest:
        bullets.append('File manifest: {0}'.format(', '.join(file_manifest[:_COMMAND_PREVIEW_LIMIT])))
    return section_payload('Start Contract', rows=rows, bullets=bullets)


def _focus_owner_wip_section(candidate: Dict[str, object]) -> Optional[dict]:
    """Return one human-readable owner-surface WIP section for the selected candidate."""
    owner_surface_wip = candidate.get('owner_surface_wip')
    owner_surface_wip = owner_surface_wip if isinstance(owner_surface_wip, dict) else {}
    blocking_task_ids = _focus_closeout_tokens(
        owner_surface_wip.get('wip_blocking_task_ids') or candidate.get('owner_wip_blocking_task_ids')
    )
    if not blocking_task_ids:
        return None
    owner_surface = str(owner_surface_wip.get('owner_surface') or '').strip()
    rows = [('Ready', 'no')]
    if owner_surface:
        rows.append(('Owner surface', owner_surface))
    bullets = [
        'Live unreplayed tasks already occupy this owner surface: {0}'.format(
            ', '.join(blocking_task_ids)
        ),
        'Close or replay the live slice before opening new scope.',
    ]
    return section_payload('Owner WIP', rows=rows, bullets=bullets)
def _focus_closeout_plan_section(candidate: Dict[str, object]) -> Optional[dict]:
    """Return one human-readable closeout plan section for the selected focus candidate."""
    closeout_plan = candidate.get('closeout_plan')
    closeout_plan = closeout_plan if isinstance(closeout_plan, dict) else {}
    if not closeout_plan:
        return None
    rows = [
        ('State', closeout_plan.get('label') or closeout_plan.get('state') or ''),
        ('Next action', closeout_plan.get('next_action') or '(not recorded)'),
    ]
    handoff_json_ref = str(closeout_plan.get('handoff_json_ref') or '').strip()
    if handoff_json_ref:
        rows.append(('Handoff', handoff_json_ref))
    owner_surface = str(closeout_plan.get('owner_surface') or '').strip()
    if owner_surface:
        rows.append(('Owner surface', owner_surface))
    proof_closure = str(closeout_plan.get('proof_closure') or '').strip()
    if proof_closure:
        rows.append(('Proof closure', proof_closure))
    integration_destination = str(closeout_plan.get('integration_destination') or '').strip()
    if integration_destination:
        rows.append(('Integrate to', integration_destination))
    projection_policy = str(closeout_plan.get('projection_policy') or '').strip()
    if projection_policy:
        rows.append(('Projection', projection_policy))
    rollback_boundary = str(closeout_plan.get('rollback_boundary') or '').strip()
    if rollback_boundary:
        rows.append(('Rollback', rollback_boundary))
    bullets = _focus_closeout_plan_bullets(closeout_plan)
    return section_payload('Close Plan', rows=rows, bullets=bullets or ['(none)'])
def _focus_closeout_plan_bullets(closeout_plan: Dict[str, object]) -> List[str]:
    """Return one bounded closeout plan bullet list for the focus human report."""
    bullets: List[str] = []
    operator_hint = str(closeout_plan.get('operator_hint') or '').strip()
    if operator_hint:
        bullets.append(operator_hint)
    closeout_gap_fields = _focus_closeout_tokens(closeout_plan.get('closeout_gap_fields'))
    if closeout_gap_fields:
        bullets.append('Missing contract fields: {0}'.format(', '.join(closeout_gap_fields)))
    break_glass_note = str(closeout_plan.get('break_glass_note') or '').strip()
    if break_glass_note:
        bullets.append('Break-glass note: {0}'.format(break_glass_note))
    break_glass_reasons = _focus_closeout_tokens(closeout_plan.get('break_glass_reasons'))
    if break_glass_reasons:
        bullets.append('Break-glass reasons: {0}'.format(', '.join(break_glass_reasons)))
    rollback_hint = str(closeout_plan.get('rollback_hint') or '').strip()
    if rollback_hint:
        bullets.append('Rollback hint: {0}'.format(rollback_hint))
    bullets.extend(
        _focus_closeout_command_bullets('Recovery', closeout_plan.get('recovery_commands'))
    )
    bullets.extend(_focus_closeout_command_bullets('Proof', closeout_plan.get('proof_commands')))
    bullets.extend(
        _focus_closeout_command_bullets('Closeout', closeout_plan.get('closeout_commands'))
    )
    return bullets
def _focus_closeout_command_bullets(label: str, values: object) -> List[str]:
    """Return one bounded list of command bullets for a closeout-plan command family."""
    commands = _focus_closeout_tokens(values)
    if not commands:
        return []
    bullets = ['{0}: {1}'.format(label, command) for command in commands[:_COMMAND_PREVIEW_LIMIT]]
    if len(commands) > _COMMAND_PREVIEW_LIMIT:
        bullets.append(
            '{0}: +{1} more command(s)'.format(
                label,
                len(commands) - _COMMAND_PREVIEW_LIMIT,
            )
        )
    return bullets
def _focus_closeout_tokens(values: object) -> List[str]:
    """Return normalized string tokens from one optional closeout-plan field."""
    if not isinstance(values, list):
        return []
    return [str(value).strip() for value in values if str(value).strip()]
def _focus_warnings(
    snapshot: object,
    *,
    awareness: Dict[str, object],
    agent_id: str,
) -> List[str]:
    """Return normalized focus warnings with convergence and selected-agent salience."""
    warnings = _dedupe_lines(
        list(getattr(snapshot, 'coordination', {}).get('warnings') or [])
        + list(awareness.get('warnings') or [])
        + list(getattr(snapshot, 'convergence', {}).get('warnings') or [])
        + _execution_mode_warnings(getattr(snapshot, 'execution_mode', {}))
    )
    agent_view = selected_agent_view(awareness, agent_id) if agent_id else None
    observation_summary = str((agent_view or {}).get('observation_summary') or '').strip()
    if not observation_summary:
        return warnings
    return _dedupe_lines(
        [*warnings, 'Selected agent {0}: {1}'.format(agent_id, observation_summary)]
    )
def _execution_mode_warnings(execution_mode: Dict[str, object]) -> List[str]:
    """Return normalized execution-mode warning strings."""
    raw = execution_mode.get('warnings')
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if str(item).strip()]
def _directive_report_section(directive_summary: Dict[str, object]) -> dict:
    """Return one human-readable report section for directive compliance."""
    end_state = (
        directive_summary.get('end_state')
        if isinstance(directive_summary.get('end_state'), dict)
        else {}
    )
    compliance = (
        directive_summary.get('compliance')
        if isinstance(directive_summary.get('compliance'), dict)
        else {}
    )
    bullets: List[str] = []
    task_drift = list(directive_summary.get('task_drift') or [])
    agent_drift = list(directive_summary.get('agent_drift') or [])
    if task_drift:
        bullets.extend(
            [
                'Task drift: {0} ({1})'.format(
                    item.get('task_id') or 'unknown',
                    ', '.join([str(value) for value in list(item.get('missing') or [])]) or 'n/a',
                )
                for item in task_drift[:10]
            ]
        )
    if agent_drift:
        bullets.extend(
            [
                'Agent drift: {0} r{1}->{2}'.format(
                    item.get('agent_id') or 'unknown',
                    item.get('current_revision') or 0,
                    item.get('expected_revision') or 0,
                )
                for item in agent_drift[:10]
            ]
        )
    return section_payload(
        'Directive',
        rows=[
            ('Directive', directive_summary.get('directive_id')),
            ('Revision', directive_summary.get('revision')),
            ('Status', directive_summary.get('status')),
            ('Public entrypoint', end_state.get('public_entrypoint')),
            ('Command registry', end_state.get('command_registry_path')),
            (
                'Compliance',
                '{0}/{1} agents, {2}/{3} tasks'.format(
                    compliance.get('acknowledged_agents') or 0,
                    compliance.get('total_agents') or 0,
                    compliance.get('aligned_tasks') or 0,
                    compliance.get('governed_tasks') or 0,
                ),
            ),
        ],
        bullets=bullets or ['(none)'],
    )
def _diagnostic_awareness_payload(
    awareness: Dict[str, object],
    *,
    agent_id: str,
) -> Dict[str, object]:
    agents = awareness.get('agents')
    agents = agents if isinstance(agents, dict) else {}
    agent_views = []
    for item in sorted(agents):
        view = selected_agent_view(awareness, item)
        if view is not None:
            agent_views.append(view)
    return {
        'summary': awareness.get('summary') or {},
        'warnings': list(awareness.get('warnings') or []),
        'recent_events': list(awareness.get('recent_events') or []),
        'sync_edges': list(awareness.get('sync_edges') or []),
        'coordination_actions': list(awareness.get('coordination_actions') or []),
        'agents': agent_views,
        'agent_view': selected_agent_view(awareness, agent_id) if agent_id else None,
    }
