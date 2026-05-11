"""Control-plane diagnostics report assembly.

Responsibility: build doctor/focus report sections and diagnostic warning projections.
Usage: imported by diagnostics command runtime and focus orchestration dependencies.
Boundary: presentation assembly only; does not read, write, or mutate control-plane storage.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.state.analysis.closeout.plan import closeout_plan_summary_lines
from di_effect_cli.control_plane.state.analysis.metrics.score import StateAnalysis
from di_effect_cli.control_plane.state.views.convergence import convergence_report_section
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    filtered_awareness_payload,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    selected_agent_observation_warning,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.views import selected_agent_view
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    agent_coordination_section,
)
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    coordination_awareness_section,
)
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    coordination_edges_section,
)
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    coordination_priority_section,
)
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    recent_coordination_section,
)
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.rendered import unique_rendered_values
from di_effect_tooling.cli.reporting.presentation import section_payload

# ============================================================================
# Types and Constants
# ============================================================================

_COMMAND_PREVIEW_LIMIT = 2

# ============================================================================
# Public API
# ============================================================================


def doctor_report_sections(
    counts: Dict[str, int],
    leases: Dict[str, Dict[str, Any]],
    projection_counts: Dict[str, int],
    warnings: List[str],
    analysis: StateAnalysis,
    execution_mode: Dict[str, Any],
    convergence: Dict[str, Any],
    directive_summary: Dict[str, Any],
    awareness: Dict[str, Any],
    *,
    agent_id: str,
) -> List[dict]:
    """Return human-readable doctor report sections."""
    provider_status = execution_mode.get('provider_status')
    provider_status_dict = provider_status if isinstance(provider_status, dict) else {}
    execution_warnings = execution_mode_warnings(execution_mode)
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
                    ', '.join([f'{name}={projection_counts[name]}' for name in projection_counts]),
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


def focus_report_sections(
    candidate: Dict[str, Any],
    *,
    summary: str,
    explain: bool,
    awareness: Dict[str, Any],
    agent_id: str,
    agent_view: Optional[Dict[str, Any]],
) -> List[dict]:
    """Return human-readable focus recommendation report sections."""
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


def focus_warnings(
    snapshot: object,
    *,
    awareness: Dict[str, Any],
    agent_id: str,
) -> List[str]:
    """Return stable focus warnings with convergence and selected-agent salience."""
    warnings = unique_rendered_values(
        list_tokens(getattr(snapshot, 'coordination', {}).get('warnings'))
        + list_tokens(awareness.get('warnings'))
        + list_tokens(getattr(snapshot, 'convergence', {}).get('warnings'))
        + execution_mode_warnings(getattr(snapshot, 'execution_mode', {}))
    )
    warning = selected_agent_observation_warning(awareness, agent_id)
    if not warning:
        return warnings
    return unique_rendered_values([*warnings, warning])


def execution_mode_warnings(execution_mode: Dict[str, Any]) -> List[str]:
    """Return normalized execution-mode warning strings."""
    raw = execution_mode.get('warnings')
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if str(item).strip()]


def diagnostic_awareness_payload(
    awareness: Dict[str, Any],
    *,
    agent_id: str,
) -> Dict[str, Any]:
    """Return filtered awareness payload for diagnostic JSON output."""
    return filtered_awareness_payload(awareness, agent_id=agent_id)


# ============================================================================
# Private Helpers
# ============================================================================


def _dict_items(value: object) -> List[Dict[str, Any]]:
    """Return dictionary entries from one dynamic JSON-like list."""
    if not isinstance(value, list):
        return []
    return [
        {str(key): item_value for key, item_value in item.items()}
        for item in value
        if isinstance(item, dict)
    ]


def _focus_start_contract_section(candidate: Dict[str, Any]) -> Optional[dict]:
    """Return one human-readable start-contract section for the selected focus candidate."""
    start_contract = candidate.get('start_contract')
    start_contract = start_contract if isinstance(start_contract, dict) else {}
    if not start_contract:
        return None
    start_gap_fields = list_tokens(start_contract.get('start_gap_fields'))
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
        'Missing start-contract fields: {}'.format(', '.join(start_gap_fields)),
    ]
    file_manifest = list_tokens(start_contract.get('file_manifest'))
    if file_manifest:
        bullets.append(
            'File manifest: {}'.format(', '.join(file_manifest[:_COMMAND_PREVIEW_LIMIT]))
        )
    return section_payload('Start Contract', rows=rows, bullets=bullets)


def _focus_owner_wip_section(candidate: Dict[str, Any]) -> Optional[dict]:
    """Return one human-readable owner-surface WIP section for the selected candidate."""
    owner_surface_wip = candidate.get('owner_surface_wip')
    owner_surface_wip = owner_surface_wip if isinstance(owner_surface_wip, dict) else {}
    blocking_task_ids = list_tokens(
        owner_surface_wip.get('wip_blocking_task_ids')
        or candidate.get('owner_wip_blocking_task_ids')
    )
    if not blocking_task_ids:
        return None
    blocking_entries = _focus_owner_wip_entries(owner_surface_wip.get('wip_blocking_entries'))
    owner_surface = str(owner_surface_wip.get('owner_surface') or '').strip()
    rows = [('Ready', 'no')]
    if owner_surface:
        rows.append(('Owner surface', owner_surface))
    if _focus_owner_wip_close_first_required(blocking_entries):
        bullets = _focus_owner_wip_blocking_bullets(
            blocking_entries,
            blocking_task_ids=blocking_task_ids,
        )
        bullets.append('Finish the earlier same-owner slice before opening new scope.')
    else:
        bullets = [
            'Live unreplayed tasks already occupy this owner surface: {}'.format(
                ', '.join(blocking_task_ids)
            ),
            'Close or replay the live slice before opening new scope.',
        ]
    return section_payload('Owner WIP', rows=rows, bullets=bullets)


def _focus_owner_wip_entries(values: object) -> List[Dict[str, Any]]:
    if not isinstance(values, list):
        return []
    return [
        {str(key): item for key, item in value.items()}
        for value in values
        if isinstance(value, dict)
    ]


def _focus_owner_wip_close_first_required(entries: List[Dict[str, Any]]) -> bool:
    return any(str(entry.get('state') or '').strip() != 'live-unreplayed' for entry in entries)


def _focus_owner_wip_blocking_bullets(
    entries: List[Dict[str, Any]],
    *,
    blocking_task_ids: List[str],
) -> List[str]:
    if not entries:
        return (
            ['Same-owner close-first blockers remain: {}'.format(', '.join(blocking_task_ids))]
            if blocking_task_ids
            else []
        )
    entry = entries[0]
    task_id = str(entry.get('task_id') or '').strip()
    label = str(entry.get('label') or '').strip()
    bullets: List[str] = []
    if task_id:
        summary = f'{task_id} ({label})' if label else task_id
        bullets.append(f'close-first: {summary}')
    bullets.extend(closeout_plan_summary_lines(entry, include_operator_hint=False))
    if len(entries) > 1:
        bullets.append(f'+{len(entries) - 1} more blocker(s)')
    return bullets


def _focus_closeout_plan_section(candidate: Dict[str, Any]) -> Optional[dict]:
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


def _focus_closeout_plan_bullets(closeout_plan: Dict[str, Any]) -> List[str]:
    """Return one bounded closeout plan bullet list for the focus human report."""
    bullets: List[str] = closeout_plan_summary_lines(closeout_plan)
    break_glass_reasons = list_tokens(closeout_plan.get('break_glass_reasons'))
    if break_glass_reasons:
        bullets.append('break-glass reasons: {}'.format(', '.join(break_glass_reasons)))
    rollback_hint = str(closeout_plan.get('rollback_hint') or '').strip()
    if rollback_hint:
        bullets.append(f'rollback hint: {rollback_hint}')
    bullets.extend(
        _focus_closeout_command_bullets('recovery', closeout_plan.get('recovery_commands'))
    )
    bullets.extend(
        _focus_closeout_command_bullets(
            'prove',
            closeout_plan.get('proof_commands'),
            skip_first=1,
        )
    )
    bullets.extend(
        _focus_closeout_command_bullets(
            'close',
            closeout_plan.get('closeout_commands'),
            skip_first=1,
        )
    )
    return bullets


def _focus_closeout_command_bullets(
    label: str,
    values: object,
    *,
    skip_first: int = 0,
) -> List[str]:
    """Return one bounded list of command bullets for a closeout-plan command family."""
    commands = list_tokens(values)[skip_first:]
    if not commands:
        return []
    bullets = [f'{label}: {command}' for command in commands[:_COMMAND_PREVIEW_LIMIT]]
    if len(commands) > _COMMAND_PREVIEW_LIMIT:
        bullets.append(f'{label}: +{len(commands) - _COMMAND_PREVIEW_LIMIT} more command(s)')
    return bullets


def _directive_report_section(directive_summary: Dict[str, Any]) -> dict:
    """Return one human-readable report section for directive compliance."""
    end_state = _dict_mapping(directive_summary.get('end_state'))
    compliance = _dict_mapping(directive_summary.get('compliance'))
    bullets: List[str] = []
    task_drift = _dict_items(directive_summary.get('task_drift'))
    agent_drift = _dict_items(directive_summary.get('agent_drift'))
    if task_drift:
        bullets.extend(
            [
                'Task drift: {} ({})'.format(
                    item.get('task_id') or 'unknown',
                    ', '.join(list_tokens(item.get('missing'))) or 'n/a',
                )
                for item in task_drift[:10]
            ]
        )
    if agent_drift:
        bullets.extend(
            [
                'Agent drift: {} r{}->{}'.format(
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
                '{}/{} agents, {}/{} tasks'.format(
                    compliance.get('acknowledged_agents') or 0,
                    compliance.get('total_agents') or 0,
                    compliance.get('aligned_tasks') or 0,
                    compliance.get('governed_tasks') or 0,
                ),
            ),
        ],
        bullets=bullets or ['(none)'],
    )


def _dict_mapping(value: object) -> Dict[str, Any]:
    """Return one string-keyed mapping from a dynamic JSON-like object."""
    if not isinstance(value, dict):
        return {}
    return {str(key): item for key, item in value.items()}
