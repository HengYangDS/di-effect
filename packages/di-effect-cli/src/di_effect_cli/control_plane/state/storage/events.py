"""Control-plane event storage.

Responsibility: Append and load control-plane transitions from the durable Chronicle event stream.
Usage: Call append_event() to persist transitions and load_events() to read normalized history.
Boundary: The Chronicle stream is the cross-agent bus; core hooks are best-effort local notifications.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import uuid
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from di_effect_cli.control_plane.core.time import now_ts
from di_effect_cli.control_plane.core.worktree import require_checkout_single_writer
from di_effect_cli.control_plane.io.lock import FileLock
from di_effect_cli.control_plane.io.paths import ensure_layout
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_core.events.constants import SEVERITY_INFO
from di_effect_core.events.context import event_context
from di_effect_core.events.context import new_scope_id
from di_effect_core.events.envelope import build_event
from di_effect_core.events.stream.descriptor import EventStreamDescriptor
from di_effect_core.hooks.core import get_global_hooks
from di_effect_tooling.process.commands.argv import build_control_plane_cli_command_text
from di_effect_tooling.repo.chronicle.envelopes import project_transition_chronicle_event
from di_effect_tooling.repo.chronicle.loading import load_transition_chronicle_rows
from di_effect_tooling.repo.chronicle.normalization import normalize_transition_chronicle_event
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.jsonl import append_jsonl_mapping_path

# ============================================================================
# Types and Constants
# ============================================================================

_CONTROL_PLANE_EVENT_STREAM_NAME = 'control-plane-chronicle'
_CONTROL_PLANE_EVENT_STREAM_KIND = 'durable-event-log'
_CONTROL_PLANE_EVENT_STREAM_TRANSPORT = 'chronicle-jsonl'
_CONTROL_PLANE_EVENT_STREAM_PATH = 'var/system/chronicle.jsonl'
_CONTROL_PLANE_EVENT_STREAM_DESCRIPTOR = EventStreamDescriptor(
    name=_CONTROL_PLANE_EVENT_STREAM_NAME,
    kind=_CONTROL_PLANE_EVENT_STREAM_KIND,
    transport=_CONTROL_PLANE_EVENT_STREAM_TRANSPORT,
    path=_CONTROL_PLANE_EVENT_STREAM_PATH,
    ack_tool='control_plane_observe',
    ack_command=build_control_plane_cli_command_text('observe'),
    poll_tool='control_plane_sync_state',
    poll_command=build_control_plane_cli_command_text('sync-state'),
)
_CONTROL_PLANE_EVENT_APPENDED = 'control_plane.event.appended'

# ============================================================================
# Public API
# ============================================================================


def append_event(event: Dict, *, paths: Optional[object] = None) -> None:
    """Append one event to the canonical control-plane chronicle."""
    runtime_paths = _resolve_runtime_paths(paths)
    root = _path_attr(runtime_paths, 'root')
    lock_file = _path_attr(runtime_paths, 'lock_file')
    chronicle_file = _path_attr(runtime_paths, 'chronicle_file')
    require_checkout_single_writer(root)
    _ensure_event_layout(runtime_paths)
    normalized = _normalize_event(event)
    chronicle_row = project_transition_chronicle_event(normalized)
    with FileLock(lock_file):
        append_jsonl_mapping_path(
            chronicle_file,
            chronicle_row,
            ensure_ascii=True,
            sort_keys=False,
            ensure_parent=True,
        )
    _emit_event_appended(normalized, paths=runtime_paths)


def load_events(*, paths: object = None) -> List[Dict]:
    """Load normalized control-plane events from the canonical chronicle."""
    runtime_paths = _resolve_runtime_paths(paths)
    chronicle_file = _path_attr(runtime_paths, 'chronicle_file')
    events: List[Dict] = []
    for loaded in load_transition_chronicle_rows(chronicle_file):
        normalized = normalize_transition_chronicle_event(loaded)
        if normalized is None:
            continue
        events.append(normalized)
    return events


def control_plane_event_stream_descriptor(
    latest_event: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Return the machine contract for the durable cross-agent event stream."""
    return _CONTROL_PLANE_EVENT_STREAM_DESCRIPTOR.to_dict(latest_event=latest_event)


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_event_appended(event: Dict[str, object], *, paths: object) -> None:
    """Emit one local hook notification after the durable Chronicle append succeeds."""
    hooks = get_global_hooks()
    if not hooks.has_listeners():
        return
    event_id = str(event.get('event_id') or '').strip()
    trace_id = str(event.get('trace_id') or '').strip()
    payload = {
        'stream': control_plane_event_stream_descriptor(),
        'event_id': event_id,
        'event_type': str(event.get('type') or '').strip(),
        'trace_id': trace_id,
        'ts': str(event.get('ts') or '').strip(),
        'actor': _mapping_payload(event.get('actor')),
        'chronicle_path': str(getattr(paths, 'chronicle_file', '') or ''),
    }
    with event_context(
        correlation_id=trace_id or event_id or _CONTROL_PLANE_EVENT_STREAM_NAME,
        scope_id=new_scope_id(),
        trace_id=trace_id or None,
    ):
        hooks.emit_event(
            build_event(
                _CONTROL_PLANE_EVENT_APPENDED,
                severity=SEVERITY_INFO,
                payload=payload,
                context={
                    'lane': 'control_plane',
                    'owner': _CONTROL_PLANE_EVENT_STREAM_NAME,
                },
                tags=('control_plane', 'chronicle', 'event_stream'),
            )
        )


def _normalize_event(event: Dict) -> Dict:
    normalized = dict(event)
    timestamp = str(normalized.get('ts') or now_ts())
    normalized['ts'] = timestamp
    normalized.setdefault('event_id', uuid.uuid4().hex)
    normalized.setdefault('trace_id', _resolve_trace_id(normalized, timestamp))
    normalized.setdefault(
        'policy_profile',
        os.environ.get('DI_EFFECT_AGENTIC_POLICY_PROFILE', '').strip(),
    )
    if not normalized.get('result'):
        normalized['result'] = 'ok'
    actor = normalized.get('actor')
    if not isinstance(actor, dict):
        actor = {}
    actor_id = (
        str(
            actor.get('id') or normalized.get('agent') or os.environ.get('AGENT_ID') or 'unknown'
        ).strip()
        or 'unknown'
    )
    actor_kind = str(actor.get('kind') or 'agent').strip() or 'agent'
    normalized['actor'] = {
        'kind': actor_kind,
        'id': actor_id,
    }
    evidence_tag = os.environ.get('DI_EFFECT_AGENTIC_EVIDENCE_TAG', '').strip()
    if evidence_tag and 'evidence_tag' not in normalized:
        normalized['evidence_tag'] = evidence_tag
    payload = normalized.get('payload')
    if not isinstance(payload, dict):
        normalized['payload'] = _build_payload(normalized)
    return normalized


def _build_payload(event: Dict) -> Dict:
    envelope_keys = {
        'event_id',
        'ts',
        'trace_id',
        'actor',
        'result',
        'policy_profile',
        'payload',
    }
    return {key: value for key, value in event.items() if key not in envelope_keys}


def _resolve_trace_id(event: Dict, timestamp: str) -> str:
    event_trace = str(event.get('trace_id') or '').strip()
    if event_trace:
        return event_trace
    env_trace = os.environ.get('DI_EFFECT_AGENTIC_TRACE_ID', '').strip()
    if env_trace:
        return env_trace
    compact = timestamp.replace('-', '').replace(':', '').replace('T', '_').replace('Z', '')
    return f'agentic-{compact}'


def _resolve_runtime_paths(paths: Optional[object]) -> RuntimeNamespace:
    """Return runtime paths with dynamic path payloads narrowed at the storage boundary."""
    if paths is None:
        return get_paths()
    return cast(RuntimeNamespace, paths)


def _path_attr(paths: RuntimeNamespace, name: str) -> Path:
    """Return one runtime path attribute as a concrete path."""
    return cast(Path, getattr(paths, name))


def _mapping_payload(value: object) -> Dict[str, object]:
    """Return one event payload mapping when the source value is mapping-shaped."""
    if not isinstance(value, dict):
        return {}
    return cast(Dict[str, object], value).copy()


def _ensure_event_layout(runtime_paths: RuntimeNamespace) -> None:
    try:
        ensure_layout(paths=runtime_paths)
    except TypeError:
        ensure_layout()
