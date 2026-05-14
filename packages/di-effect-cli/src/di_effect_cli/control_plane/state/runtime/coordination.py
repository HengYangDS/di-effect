"""Persistent coordination-action runtime state helpers.

Responsibility: Persist and project lifecycle metadata for derived coordination actions.
Usage: Sync current action state from snapshots and enrich awareness on read paths.
Boundary: Reads and writes only coordination runtime artifacts; never mutates task state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.core.time import now_ts
from di_effect_cli.control_plane.core.worktree import require_checkout_single_writer
from di_effect_cli.control_plane.io.json import read_json
from di_effect_cli.control_plane.io.json import write_json
from di_effect_cli.control_plane.io.paths import ensure_layout
from di_effect_cli.control_plane.io.paths import resolve_runtime_paths
from di_effect_cli.control_plane.payload.coercion import object_dict
from di_effect_cli.control_plane.payload.coercion import object_record_map
from di_effect_cli.control_plane.state.runtime._coordination_projection import (
    _coordination_action_claim_sort_rank,
)
from di_effect_cli.control_plane.state.runtime._coordination_projection import (
    _coordination_lifecycle_events,
)
from di_effect_cli.control_plane.state.runtime._coordination_projection import (
    _enriched_action_payload,
)
from di_effect_cli.control_plane.state.runtime._coordination_projection import (
    _enriched_claim_state_payload,
)
from di_effect_cli.control_plane.state.runtime._coordination_projection import (
    _enriched_escalation_timing_payload,
)
from di_effect_cli.control_plane.state.runtime._coordination_projection import (
    _reset_claim_runtime_status,
)
from di_effect_cli.control_plane.state.runtime._coordination_projection import (
    _runtime_peer_claim_owner,
)
from di_effect_cli.control_plane.state.runtime._coordination_records import _normalized_actions
from di_effect_cli.control_plane.state.runtime._coordination_records import (
    _normalized_runtime_payload,
)
from di_effect_cli.control_plane.state.runtime._coordination_records import _opened_runtime_record
from di_effect_cli.control_plane.state.runtime._coordination_records import (
    _project_runtime_observation_metadata,
)
from di_effect_cli.control_plane.state.runtime._coordination_records import _runtime_action_record
from di_effect_cli.control_plane.state.runtime._coordination_records import _synced_runtime_payload
from di_effect_cli.control_plane.state.runtime._coordination_records import _updated_runtime_record
from di_effect_cli.control_plane.state.runtime._coordination_support import (
    _COORDINATION_RUNTIME_VERSION,
)
from di_effect_cli.control_plane.state.runtime._coordination_support import (
    _DEFAULT_BLOCKING_ESCALATION_SECONDS,
)
from di_effect_cli.control_plane.state.runtime._coordination_support import (
    _DEFAULT_CLAIM_PROGRESS_TIMEOUT_SECONDS,
)
from di_effect_cli.control_plane.state.runtime._coordination_support import _coordination_file
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    _coordination_action_reclaimable_now,
)
from di_effect_cli.control_plane.state.runtime.coordination_claims import coordination_action_key
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_takeover_requires_force,
)
from di_effect_cli.control_plane.state.runtime.directives import load_runtime_directive
from di_effect_cli.control_plane.state.storage.events import append_event
from di_effect_tooling.runtime.shape import int_value

# ============================================================================
# Public API
# ============================================================================


def load_coordination_runtime(*, paths: Optional[object] = None) -> Dict[str, object]:
    """Return normalized coordination runtime state."""
    runtime_paths = resolve_runtime_paths(paths)
    payload = read_json(_coordination_file(runtime_paths)) or {}
    return _normalized_runtime_payload(payload)


def enrich_coordination_awareness(
    awareness: Dict[str, Any],
    *,
    paths: Optional[object] = None,
    runtime_state: Optional[Dict[str, object]] = None,
) -> Dict[str, Any]:
    """Project persisted lifecycle metadata onto one awareness snapshot."""
    if not isinstance(awareness, dict):
        return {}
    state = (
        _normalized_runtime_payload(runtime_state or {})
        if runtime_state is not None
        else load_coordination_runtime(paths=paths)
    )
    summary = dict(awareness.get('summary') or {})
    agents = awareness.get('agents')
    agents = agents if isinstance(agents, dict) else {}
    tasks = awareness.get('tasks')
    tasks = tasks if isinstance(tasks, dict) else {}
    activity_index = awareness.get('_activity_index')
    activity_index = activity_index if isinstance(activity_index, dict) else {}
    coordination_policy = _coordination_policy(paths=paths)
    observed_now_ts = now_ts()
    actions: List[Dict[str, object]] = []
    acked_count = 0
    claimed_count = 0
    reclaimable_count = 0
    escalated_count = 0
    for raw_action in list(awareness.get('coordination_actions') or []):
        action = dict(raw_action) if isinstance(raw_action, dict) else {}
        if not action:
            continue
        key = coordination_action_key(action)
        record = _runtime_action_record(state, key, action=action)
        if record:
            action = _enriched_action_payload(action, record)
            action = _enriched_escalation_timing_payload(
                action,
                record=record,
                observed_now_ts=observed_now_ts,
                coordination_policy=coordination_policy,
            )
        action = _enriched_claim_state_payload(
            action,
            agents=agents,
            tasks=tasks,
            activity_index=activity_index,
            observed_now_ts=observed_now_ts,
            coordination_policy=coordination_policy,
        )
        if bool(action.get('acked')):
            acked_count += 1
        if bool(action.get('claimed')):
            claimed_count += 1
        if _coordination_action_reclaimable_now(action):
            reclaimable_count += 1
        if bool(action.get('escalated')):
            escalated_count += 1
        actions.append(action)
    indexed_actions = list(enumerate(actions))
    indexed_actions.sort(
        key=lambda item: (
            0 if bool(item[1].get('escalated')) else 1,
            _coordination_action_claim_sort_rank(item[1]),
            0 if not bool(item[1].get('acked')) else 1,
            item[0],
        )
    )
    summary['acked_coordination_actions'] = acked_count
    summary['claimed_coordination_actions'] = claimed_count
    summary['reclaimable_coordination_actions'] = reclaimable_count
    summary['escalated_coordination_actions'] = escalated_count
    payload = dict(awareness)
    payload['summary'] = summary
    payload['coordination_actions'] = [action for _, action in indexed_actions]
    return payload


def sync_coordination_runtime(
    snapshot: object,
    *,
    paths: Optional[object] = None,
    enforce_single_writer: bool = True,
    emit_events: bool = False,
    current_agent_id: object = None,
) -> Dict[str, object]:
    """Sync current awareness actions into runtime state and return enriched awareness."""
    runtime_paths = resolve_runtime_paths(
        paths if paths is not None else getattr(snapshot, 'paths', None)
    )
    if enforce_single_writer:
        require_checkout_single_writer(
            getattr(runtime_paths, 'root', None) or getattr(runtime_paths, 'checkout_root', None),
            current_agent_id=current_agent_id,
        )
    awareness = getattr(snapshot, 'awareness', {})
    awareness = awareness if isinstance(awareness, dict) else {}
    current_state = load_coordination_runtime(paths=runtime_paths)
    coordination_policy = _coordination_policy(paths=runtime_paths)
    synced_state = _synced_runtime_payload(
        current_state,
        awareness,
        seen_ts=now_ts(),
        coordination_policy=coordination_policy,
    )
    enriched = enrich_coordination_awareness(
        awareness,
        paths=runtime_paths,
        runtime_state=synced_state,
    )
    projected_state = _project_runtime_observation_metadata(
        synced_state,
        awareness=enriched,
    )
    lifecycle_events = (
        _coordination_lifecycle_events(current_state, projected_state) if emit_events else []
    )
    if projected_state != current_state:
        ensure_layout(paths=runtime_paths)
        write_json(_coordination_file(runtime_paths), projected_state)
    for event in lifecycle_events:
        append_event(event, paths=runtime_paths)
    if lifecycle_events:
        enriched['_coordination_lifecycle_events_emitted'] = len(lifecycle_events)
    return enriched


def ack_coordination_actions(
    actions: List[Dict[str, Any]],
    *,
    actor_agent_id: str,
    note: str = '',
    paths: Optional[object] = None,
    enforce_single_writer: bool = True,
) -> List[Dict[str, object]]:
    """Mark the selected coordination actions as acknowledged by one agent."""
    runtime_paths = resolve_runtime_paths(paths)
    if enforce_single_writer:
        require_checkout_single_writer(
            getattr(runtime_paths, 'root', None) or getattr(runtime_paths, 'checkout_root', None)
        )
    current_state = load_coordination_runtime(paths=runtime_paths)
    synced_state = _normalized_runtime_payload(current_state)
    records = object_record_map(synced_state.get('actions'))
    acknowledged: List[Dict[str, object]] = []
    ack_ts = now_ts()
    coordination_policy = _coordination_policy(paths=runtime_paths)
    actor = str(actor_agent_id or '').strip()
    note_text = str(note or '').strip()
    for action in _normalized_actions(actions):
        key = coordination_action_key(action)
        if not key:
            continue
        record = records.get(key)
        if record is None:
            record = _opened_runtime_record(
                action,
                key,
                seen_ts=ack_ts,
                cycle=1,
                coordination_policy=coordination_policy,
            )
        elif not bool(record.get('active')):
            cycle = max(1, int_value(record.get('cycle'), default=1) + 1)
            record = _opened_runtime_record(
                action,
                key,
                seen_ts=ack_ts,
                cycle=cycle,
                coordination_policy=coordination_policy,
            )
        else:
            record = _updated_runtime_record(
                record,
                action,
                seen_ts=ack_ts,
                coordination_policy=coordination_policy,
            )
        record['acked_ts'] = ack_ts
        record['acked_by_agent_id'] = actor
        if note_text:
            record['ack_note'] = note_text
        records[key] = record
        acknowledged.append(_enriched_action_payload(action, record))
    next_state = _normalized_runtime_payload(
        {
            'version': _COORDINATION_RUNTIME_VERSION,
            'actions': records,
        }
    )
    if next_state != current_state:
        ensure_layout(paths=runtime_paths)
        write_json(_coordination_file(runtime_paths), next_state)
    return acknowledged


def claim_coordination_actions(
    actions: List[Dict[str, Any]],
    *,
    actor_agent_id: str,
    note: str = '',
    force: bool = False,
    paths: Optional[object] = None,
    enforce_single_writer: bool = True,
) -> List[Dict[str, object]]:
    """Mark the selected coordination actions as claimed by one agent."""
    runtime_paths = resolve_runtime_paths(paths)
    if enforce_single_writer:
        require_checkout_single_writer(
            getattr(runtime_paths, 'root', None) or getattr(runtime_paths, 'checkout_root', None)
        )
    current_state = load_coordination_runtime(paths=runtime_paths)
    synced_state = _normalized_runtime_payload(current_state)
    records = object_record_map(synced_state.get('actions'))
    claimed: List[Dict[str, object]] = []
    claim_ts = now_ts()
    coordination_policy = _coordination_policy(paths=runtime_paths)
    actor = str(actor_agent_id or '').strip()
    note_text = str(note or '').strip()
    for action in _normalized_actions(actions):
        key = coordination_action_key(action)
        if not key:
            continue
        record = records.get(key)
        peer_claim_owner = _runtime_peer_claim_owner(
            action,
            record=record,
            actor_agent_id=actor,
        )
        if (
            peer_claim_owner
            and not force
            and coordination_action_takeover_requires_force(
                action,
                agent_id=actor,
            )
        ):
            continue
        if record is None:
            record = _opened_runtime_record(
                action,
                key,
                seen_ts=claim_ts,
                cycle=1,
                coordination_policy=coordination_policy,
            )
        elif not bool(record.get('active')):
            cycle = max(1, int_value(record.get('cycle'), default=1) + 1)
            record = _opened_runtime_record(
                action,
                key,
                seen_ts=claim_ts,
                cycle=cycle,
                coordination_policy=coordination_policy,
            )
        else:
            record = _updated_runtime_record(
                record,
                action,
                seen_ts=claim_ts,
                coordination_policy=coordination_policy,
            )
        record['claimed_ts'] = claim_ts
        record['claimed_by_agent_id'] = actor
        if note_text:
            record['claim_note'] = note_text
        record = _reset_claim_runtime_status(
            record,
            claimed_ts=claim_ts,
            coordination_policy=coordination_policy,
        )
        records[key] = record
        claimed_action = _enriched_action_payload(action, record)
        if peer_claim_owner:
            claimed_action['reclaimed_from_agent_id'] = peer_claim_owner
        claimed.append(claimed_action)
    next_state = _normalized_runtime_payload(
        {
            'version': _COORDINATION_RUNTIME_VERSION,
            'actions': records,
        }
    )
    if next_state != current_state:
        ensure_layout(paths=runtime_paths)
        write_json(_coordination_file(runtime_paths), next_state)
    return claimed


# ============================================================================
# Private Helpers
# ============================================================================


def _coordination_policy(*, paths: Optional[object] = None) -> Dict[str, int]:
    directive = load_runtime_directive(paths=paths)
    runtime_projection = object_dict(directive.get('runtime_projection'))
    policy = object_dict(runtime_projection.get('coordination_policy'))
    return {
        'blocking_escalation_seconds': _positive_int(
            policy.get('blocking_escalation_seconds'),
            default=_DEFAULT_BLOCKING_ESCALATION_SECONDS,
        ),
        'claim_progress_timeout_seconds': _positive_int(
            policy.get('claim_progress_timeout_seconds'),
            default=_DEFAULT_CLAIM_PROGRESS_TIMEOUT_SECONDS,
        ),
    }


def _positive_int(value: object, *, default: int) -> int:
    try:
        normalized = int_value(value, default=default)
    except (TypeError, ValueError):
        return default
    return normalized if normalized > 0 else default
