"""Control-plane event storage.

Responsibility: Append and load control-plane task transitions from the canonical chronicle.
Usage: Call append_event() to persist transitions and load_events() to read normalized history.
Boundary: Does not interpret task semantics beyond chronicle serialization.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import uuid
from typing import Dict
from typing import List

from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.io.lock import FileLock
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.io.paths import get_paths
from di_effect_stdlib.config.loaders.files import append_jsonl_mapping
from di_effect_tooling.repo.chronicle_runtime import load_transition_chronicle_rows
from di_effect_tooling.repo.chronicle_runtime import normalize_transition_chronicle_event
from di_effect_tooling.repo.chronicle_runtime import project_transition_chronicle_event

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
    """Append one event to the canonical control-plane chronicle.

    Args:
        event (Dict): Event payload to append.
    """
    ensure_layout()
    normalized = _normalize_event(event)
    paths = get_paths()
    chronicle_row = project_transition_chronicle_event(normalized)
    with FileLock(paths.lock_file):
        append_jsonl_mapping(
            paths.chronicle_file,
            chronicle_row,
            ensure_ascii=True,
            sort_keys=False,
            ensure_parent=True,
        )


def load_events() -> List[Dict]:
    """Load normalized control-plane events from the canonical chronicle.

    Returns:
        List[Dict]: Parsed event records.
    """
    paths = get_paths()
    events: List[Dict] = []
    for loaded in load_transition_chronicle_rows(paths.chronicle_file):
        normalized = normalize_transition_chronicle_event(loaded)
        if normalized is None:
            continue
        events.append(normalized)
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
