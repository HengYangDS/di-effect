"""Tests for control-plane observation finalization."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.commands.operations.observation.command import (
    finalize_agent_observation_sync,
)

# ============================================================================
# Private Helpers
# ============================================================================


class _Snapshot:
    """Minimal snapshot fixture with an observable label."""

    def __init__(self, label: str) -> None:
        self.label = label


# ============================================================================
# Tests
# ============================================================================


def test_finalize_agent_observation_sync_acks_after_view_sync_events() -> None:
    snapshots = [
        _Snapshot('initial'),
        _Snapshot('before-sync'),
        _Snapshot('after-sync-events'),
        _Snapshot('after-final-ack'),
    ]
    acked: List[str] = []
    sync_calls: List[Dict[str, object]] = []

    def resolve_snapshot_fn(*, paths: object) -> _Snapshot:
        assert paths == 'paths'
        return snapshots.pop(0)

    def ack_observation_fn(agent_id: str, snapshot: _Snapshot, **_kwargs: object) -> None:
        assert agent_id == 'agent-a'
        acked.append(snapshot.label)

    def sync_control_plane_views_fn(**kwargs: object) -> None:
        sync_calls.append(dict(kwargs))

    finalize_agent_observation_sync(
        'agent-a',
        paths='paths',
        resolve_snapshot_fn=resolve_snapshot_fn,
        ack_observation_fn=ack_observation_fn,
        sync_control_plane_views_fn=sync_control_plane_views_fn,
        coordination_task_ids=['task-1'],
    )

    assert acked == ['initial', 'after-sync-events']
    assert [call['snapshot'].label for call in sync_calls] == ['before-sync', 'after-final-ack']
    assert sync_calls[0]['current_agent_id'] == 'agent-a'
    assert sync_calls[0]['emit_coordination_events'] is True
    assert sync_calls[1]['current_agent_id'] == 'agent-a'
    assert sync_calls[1]['emit_coordination_events'] is False
