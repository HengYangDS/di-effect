"""Tests for control-plane coordination runtime lifecycle compaction."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_cli.control_plane.state.runtime._coordination_projection import (
    _coordination_lifecycle_events,
)
from di_effect_cli.control_plane.state.runtime._coordination_records import _synced_runtime_payload

# ============================================================================
# Private Helpers
# ============================================================================


def _record(**overrides: object) -> Dict[str, object]:
    payload: Dict[str, object] = {
        'key': 'agents=agent-a,agent-b|tasks=task-1',
        'active': True,
        'cycle': 1,
        'kind': 'handoff-sync',
        'severity': 'action',
        'agent_ids': ['agent-a', 'agent-b'],
        'task_ids': ['task-1'],
        'claimed_ts': '2026-05-14T00:00:00Z',
        'claimed_by_agent_id': 'agent-a',
        'claim_state': 'stuck-owner',
        'claimed_reclaimable': True,
        'claim_takeover_allowed': True,
        'claim_takeover_now': True,
        'claim_reclaimable_observed_ts': '2026-05-14T00:05:00Z',
    }
    payload.update(overrides)
    return payload


def _state(record: Dict[str, object]) -> Dict[str, object]:
    return {'version': 3, 'actions': {str(record.get('key')): record}}


# ============================================================================
# Tests
# ============================================================================


def test_reopened_same_claim_does_not_emit_duplicate_reclaimable_event() -> None:
    previous = _record(active=False, cycle=1)
    next_record = _record(active=True, cycle=2)

    events = _coordination_lifecycle_events(  # noqa: SLF001
        _state(previous),
        _state(next_record),
    )

    assert events == []


def test_reopened_new_claim_emits_reclaimable_event() -> None:
    previous = _record(active=False, cycle=1)
    next_record = _record(
        active=True,
        cycle=2,
        claimed_ts='2026-05-14T00:10:00Z',
        claim_reclaimable_observed_ts='2026-05-14T00:15:00Z',
    )

    events = _coordination_lifecycle_events(  # noqa: SLF001
        _state(previous),
        _state(next_record),
    )

    assert [event['type'] for event in events] == ['coordination.reclaimable']
    assert events[0]['claimed_by_agent_id'] == 'agent-a'
    assert events[0]['claimed_ts'] == '2026-05-14T00:10:00Z'


def test_reopened_same_claim_preserves_reclaimable_observation_marker() -> None:
    previous = _record(active=False, cycle=1)
    synced = _synced_runtime_payload(  # noqa: SLF001
        _state(previous),
        {
            'coordination_actions': [
                {
                    'kind': 'handoff-sync',
                    'severity': 'action',
                    'agent_ids': ['agent-a', 'agent-b'],
                    'task_ids': ['task-1'],
                    'claimed_ts': '2026-05-14T00:00:00Z',
                    'claimed_by_agent_id': 'agent-a',
                }
            ]
        },
        seen_ts='2026-05-14T00:30:00Z',
        coordination_policy={
            'blocking_escalation_seconds': 180,
            'claim_progress_timeout_seconds': 300,
        },
    )

    reopened = synced['actions']['agents=agent-a,agent-b|tasks=task-1']

    assert reopened['active'] is True
    assert reopened['cycle'] == 2
    assert reopened['claim_reclaimable_observed_ts'] == '2026-05-14T00:05:00Z'
