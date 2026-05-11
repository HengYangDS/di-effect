"""Observation-gate remediation helpers.

Responsibility: render blocking reasons, user-facing errors, and canonical follow-up commands.
Usage: imported by observation command surfaces and tests that need canonical remediation payloads.
Boundary: pure rendering policy; does not read or mutate control-plane storage.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    explicit_progress_pulse_followup_payload,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    observe_followup_payload,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    silent_pulse_followup_payload,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    stale_progress_followup_command,
)
from di_effect_core.normalize.tokens.numbers import non_negative_int_token

# ============================================================================
# Public API
# ============================================================================


def observation_gate_blocking_reasons(
    *,
    agent_id: str,
    agent_view: Dict[str, object],
    blocking_state: str,
    action_label: str,
) -> List[str]:
    """Return normalized blocking reasons for one gate result."""
    summary = _observation_gate_state_summary(
        agent_view,
        blocking_state=blocking_state,
    )
    requirement = _observation_gate_requirement(blocking_state)
    return [f'Agent {agent_id} is {summary}; refusing {action_label} until {requirement}.']


def observation_gate_error_message(
    *,
    agent_id: str,
    action_label: str,
    agent_view: Dict[str, object],
    blocking_state: str,
    coordination_task_ids: List[str],
    extra_context_refs: List[str],
    force_available: bool,
) -> str:
    """Return one user-facing observation-gate error message."""
    summary = _observation_gate_state_summary(
        agent_view,
        blocking_state=blocking_state,
    )
    requirement = _observation_gate_requirement(blocking_state)
    observe_command = _observation_gate_followup_command(
        agent_view=agent_view,
        blocking_state=blocking_state,
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
    )
    if force_available:
        return (
            f'Agent {agent_id} is {summary}; refusing {action_label} until {requirement}. '
            f'Run `{observe_command}` first, or use `--force` to override.'
        )
    return (
        f'Agent {agent_id} is {summary}; refusing {action_label} until {requirement}. '
        f'Run `{observe_command}` first.'
    )


def observed_marker(agent_view: Dict[str, object]) -> str:
    """Return the compact observed event/timestamp marker for reports."""
    event_id = str(agent_view.get('observed_event_id') or '').strip()
    observed_ts = str(agent_view.get('observed_ts') or '').strip()
    if event_id and observed_ts:
        return f'{event_id} @ {observed_ts}'
    return event_id or observed_ts


def observation_gate_remediation(
    *,
    agent_view: Dict[str, object],
    blocking_state: str,
    coordination_task_ids: List[str],
    extra_context_refs: List[str],
) -> List[Dict[str, object]]:
    """Return canonical remediation payloads for one gate result."""
    if blocking_state == 'stale-progress':
        return [_explicit_progress_pulse_remediation(agent_view)]
    if blocking_state in ('missing-heartbeat', 'stale-heartbeat'):
        return [pulse_remediation()]
    return [
        _normalized_followup_payload(
            observe_followup_payload(
                agent_view,
                task_ids=coordination_task_ids,
                context_refs=extra_context_refs,
            )
        )
    ]


def pulse_remediation() -> Dict[str, object]:
    """Return the canonical silent pulse remediation payload."""
    return _normalized_followup_payload(silent_pulse_followup_payload())


# ============================================================================
# Private Helpers
# ============================================================================


def _observation_gate_state_summary(
    agent_view: Dict[str, object],
    *,
    blocking_state: str,
) -> str:
    if blocking_state == 'stale-progress':
        return _stale_progress_summary(agent_view)
    summary = str(agent_view.get('observation_summary') or '').strip()
    if summary:
        return summary
    if blocking_state == 'missing-heartbeat':
        return 'missing heartbeat; this agent may be operating on stale memory'
    if blocking_state == 'stale-heartbeat':
        return 'heartbeat stale; repo coordination state may have drifted'
    return 'lagging on unread coordination updates'


def _stale_progress_summary(agent_view: Dict[str, object]) -> str:
    progress_age_seconds = non_negative_int_token(agent_view.get('progress_age_seconds'))
    if progress_age_seconds > 0:
        return f'publishing stale progress; last live progress update was {progress_age_seconds} seconds ago'
    return 'publishing stale progress; fresh live progress has not been published'


def _observation_gate_requirement(blocking_state: str) -> str:
    if blocking_state == 'stale-progress':
        return 'fresh live progress is published'
    return 'current control-plane state is observed'


def _observation_gate_followup_command(
    *,
    agent_view: Dict[str, object],
    blocking_state: str,
    coordination_task_ids: List[str],
    extra_context_refs: List[str],
) -> str:
    if blocking_state == 'stale-progress':
        return stale_progress_followup_command()
    if blocking_state in ('missing-heartbeat', 'stale-heartbeat'):
        return str(pulse_remediation().get('command') or '')
    return str(
        observe_followup_payload(
            agent_view,
            task_ids=coordination_task_ids,
            context_refs=extra_context_refs,
        ).get('command')
        or ''
    )


def _explicit_progress_pulse_remediation(agent_view: Dict[str, object]) -> Dict[str, object]:
    return _normalized_followup_payload(explicit_progress_pulse_followup_payload(agent_view))


def _normalized_followup_payload(payload: Dict[str, object]) -> Dict[str, object]:
    normalized = dict(payload)
    for key in ('agent_id', 'kind', 'priority', 'reasons'):
        normalized.pop(key, None)
    return normalized
