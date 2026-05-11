"""Tests for di_effect_contracts.repo.events.rows."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone

from di_effect_contracts.repo.events.lease import LEASE_ACQUIRE_EVENT_TYPE
from di_effect_contracts.repo.events.rows import event_has
from di_effect_contracts.repo.events.rows import event_status
from di_effect_contracts.repo.events.rows import event_task_id
from di_effect_contracts.repo.events.rows import event_text
from di_effect_contracts.repo.events.rows import event_timestamp
from di_effect_contracts.repo.events.rows import event_timestamp_token
from di_effect_contracts.repo.events.rows import event_type
from di_effect_contracts.repo.events.rows import event_value

# ============================================================================
# Tests
# ============================================================================


def test_event_rows_normalize_chronicle_payload_fields() -> None:
    row = {
        'type': 'kernel.chronicle',
        'generated_at_utc': '2099-01-02T03:04:05Z',
        'payload': {
            'type': 'task.move',
            'task_id': 'refactor-demo-1',
            'status': 'done',
            'agent': 'agent-a',
        },
    }

    assert event_type(row) == 'task.move'
    assert event_task_id(row) == 'refactor-demo-1'
    assert event_status(row) == 'done'
    assert event_text(row, 'agent') == 'agent-a'
    assert event_text(row, 'ts') == '2099-01-02T03:04:05Z'
    assert event_timestamp_token(row) == '2099-01-02T03:04:05Z'
    assert event_timestamp(row) == datetime(2099, 1, 2, 3, 4, 5, tzinfo=timezone.utc)


def test_event_rows_force_lease_acquire_status_to_now() -> None:
    row = {
        'type': LEASE_ACQUIRE_EVENT_TYPE,
        'status': 'in_progress',
        'payload': {
            'task_id': 'TASK-1',
        },
    }

    assert event_status(row) == 'now'


def test_event_rows_normalize_historical_claim_alias() -> None:
    row = {
        'type': 'claim',
        'payload': {
            'task_id': 'TASK-1',
        },
    }

    assert event_type(row) == LEASE_ACQUIRE_EVENT_TYPE
    assert event_status(row) == 'now'


def test_event_rows_event_value_supports_explicit_payload_presence() -> None:
    row = {
        'goal': '',
        'payload': {
            'goal': 'payload-goal',
            'acceptance': [],
        },
    }

    assert event_has(row, 'goal') is True
    assert event_has(row, 'acceptance') is True
    assert event_value(row, 'goal') == ''
    assert event_value(row, 'acceptance') == []
    assert event_text(row, 'goal', default='fallback') == 'fallback'
