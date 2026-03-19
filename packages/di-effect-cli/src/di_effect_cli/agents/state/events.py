"""Control-plane event storage.

Responsibility: Append and load control-plane events from the shared log.
Usage: Call append_event() to persist events and load_events() to read history.
Boundary: Does not interpret event semantics beyond serialization.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import uuid
from typing import Dict
from typing import List

from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.io.json import json_line
from di_effect_cli.agents.io.lock import FileLock
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.io.paths import get_paths

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'append_event',
    'load_events',
]

# ============================================================================
# Public API
# ============================================================================


def append_event(event: Dict) -> None:
    """Append an event to the control-plane event log.

    Args:
        event (Dict): Event payload to append.
    """
    ensure_layout()
    normalized = _normalize_event(event)
    paths = get_paths()
    with FileLock(paths.lock_file), paths.events_file.open(
        'a', encoding='utf-8', newline='\n'
    ) as handle:
        handle.write(json_line(normalized))


def load_events() -> List[Dict]:
    """Load all events from the control-plane event log.

    Returns:
        List[Dict]: Parsed event records.
    """
    paths = get_paths()
    if not paths.events_file.exists():
        return []
    events: List[Dict] = []
    for raw in paths.events_file.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            loaded = json.loads(line)
        except json.JSONDecodeError:
            continue
        events.append(_normalize_loaded_event(loaded))
    return events


# ============================================================================
# Private Helpers
# ============================================================================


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
    return 'agentic-{0}'.format(compact)


def _normalize_loaded_event(event: Dict) -> Dict:
    payload = event.get('payload')
    payload_dict = payload if isinstance(payload, dict) else {}
    if 'type' not in event and 'type' in payload_dict:
        event['type'] = payload_dict['type']
    if 'task_id' not in event and 'task_id' in payload_dict:
        event['task_id'] = payload_dict['task_id']
    return event
