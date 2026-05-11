"""Observation follow-up command and action payload projection.

Responsibility: Build canonical machine-readable follow-ups for stale coordination observation.
Usage: Import from command surfaces and sync-state projection when an agent must observe or pulse.
Boundary: Pure payload projection only; no control-plane reads or mutation side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_cli.control_plane.state.views.coordination.awareness.scope import (
    observation_followup_scope,
)
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.text import collect_value_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.process.commands.argv import build_control_plane_cli_command
from di_effect_tooling.process.commands.argv import build_control_plane_cli_command_text
from di_effect_tooling.process.commands.rendering import format_command

# ============================================================================
# Public API
# ============================================================================


def observe_command_for_scope(
    *,
    task_ids: object = (),
    context_refs: object = (),
) -> str:
    """Return one CLI command string that acknowledges the selected observation scope."""
    command = build_control_plane_cli_command('observe')
    for task_id in collect_value_tokens(task_ids):
        command.extend(['--task', task_id])
    for ref in collect_value_tokens(context_refs):
        command.extend(['--ref', ref])
    return format_command(command)


def observation_followup_command(
    agent_view: Dict[str, object],
    *,
    task_id: str = '',
    extra_task_ids: object = (),
    extra_context_refs: object = (),
) -> str:
    """Return one follow-up observe command when the selected agent is lagging."""
    if text_token(agent_view.get('observation_state')) != 'lagging':
        return ''
    scope = observation_followup_scope(
        agent_view,
        task_id=task_id,
        extra_task_ids=extra_task_ids,
        extra_context_refs=extra_context_refs,
    )
    return observe_command_for_scope(
        task_ids=scope['task_ids'][:3],
        context_refs=scope['context_refs'][:3],
    )


def observe_followup_payload(
    agent_view: Dict[str, object],
    *,
    task_ids: object = (),
    context_refs: object = (),
    message: str = (
        'Acknowledge the latest control-plane state and refresh the current agent '
        'heartbeat before retrying.'
    ),
    reasons: object = (),
    priority: str = 'required',
) -> Dict[str, object]:
    """Return one canonical observe follow-up action payload."""
    explicit_context_refs = collect_value_tokens(context_refs)
    scope = observation_followup_scope(
        agent_view,
        extra_task_ids=task_ids,
        extra_context_refs=explicit_context_refs,
    )
    selected_task_ids = scope['task_ids']
    selected_context_refs = scope['context_refs']
    command = observation_followup_command(
        agent_view,
        extra_task_ids=selected_task_ids,
        extra_context_refs=explicit_context_refs,
    ) or observe_command_for_scope(
        task_ids=selected_task_ids,
        context_refs=selected_context_refs,
    )
    payload: Dict[str, object] = {
        'kind': 'observe',
        'priority': text_token(priority) or 'required',
        'tool': 'control_plane_observe',
        'command': command,
        'task_ids': selected_task_ids,
        'refs': explicit_context_refs,
        'message': text_token(message),
    }
    agent_id = text_token(agent_view.get('agent_id'))
    if agent_id:
        payload['agent_id'] = agent_id
    normalized_reasons = list_tokens(reasons)
    if normalized_reasons:
        payload['reasons'] = normalized_reasons
    return payload


def silent_pulse_followup_payload(
    *,
    agent_id: str = '',
    message: str = 'Refresh the current agent heartbeat before retrying.',
    reasons: object = (),
    priority: str = 'required',
) -> Dict[str, object]:
    """Return one canonical silent pulse follow-up action payload."""
    payload: Dict[str, object] = {
        'kind': 'pulse',
        'priority': text_token(priority) or 'required',
        'tool': 'control_plane_pulse',
        'command': build_control_plane_cli_command_text('pulse', '--silent'),
        'silent': True,
        'message': text_token(message),
    }
    token = text_token(agent_id)
    if token:
        payload['agent_id'] = token
    normalized_reasons = list_tokens(reasons)
    if normalized_reasons:
        payload['reasons'] = normalized_reasons
    return payload


def stale_progress_followup_command() -> str:
    """Return the canonical explicit-progress pulse command."""
    return build_control_plane_cli_command_text(
        'pulse',
        '--silent',
        '--phase',
        '<phase>',
        '--summary',
        '<fresh summary>',
        '--next-step',
        '<fresh next step>',
    )


def explicit_progress_pulse_followup_payload(
    agent_view: Dict[str, object],
    *,
    message: str = 'Publish a fresh live progress update before retrying.',
    reasons: object = (),
    priority: str = 'required',
) -> Dict[str, object]:
    """Return one canonical explicit-progress pulse follow-up action payload."""
    payload = silent_pulse_followup_payload(
        agent_id=text_token(agent_view.get('agent_id')),
        message=message,
        reasons=reasons,
        priority=priority,
    )
    payload['command'] = stale_progress_followup_command()
    payload['require_explicit_progress'] = True
    payload['required_fields'] = ['phase', 'summary', 'next_step']
    progress_age_seconds = non_negative_int_token(agent_view.get('progress_age_seconds'))
    if progress_age_seconds > 0:
        payload['stale_progress_age_seconds'] = progress_age_seconds
    phase_hint = text_token(agent_view.get('progress_phase'))
    summary_hint = text_token(agent_view.get('progress_summary'))
    next_step_hint = text_token(agent_view.get('progress_next_step'))
    blockers_hint = list_tokens(agent_view.get('progress_blockers'))
    owned_paths_hint = list_tokens(agent_view.get('progress_owned_paths'))
    evidence_refs_hint = list_tokens(agent_view.get('progress_evidence_refs'))
    if phase_hint:
        payload['phase_hint'] = phase_hint
    if summary_hint:
        payload['summary_hint'] = summary_hint
    if next_step_hint:
        payload['next_step_hint'] = next_step_hint
    if blockers_hint:
        payload['blockers_hint'] = blockers_hint
    if owned_paths_hint:
        payload['owned_paths_hint'] = owned_paths_hint
    if evidence_refs_hint:
        payload['evidence_refs_hint'] = evidence_refs_hint
    return payload
