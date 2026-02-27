"""ACP-2 agent presence helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import socket
from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Dict
from typing import List

from scripts.agents.core.paths import _paths
from scripts.agents.core.time import _now_ts
from scripts.agents.core.time import _parse_ts
from scripts.agents.core.utils import _read_json

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_load_agent_heartbeats',
    '_write_agent_heartbeat',
]

# ============================================================================
# Helpers
# ============================================================================


def _write_agent_heartbeat(agent_id: str) -> None:
    paths = _paths()
    agents_dir = paths.base_dir / 'agents'
    agents_dir.mkdir(parents=True, exist_ok=True)
    payload: Dict[str, Any] = {
        'agent_id': agent_id,
        'ts': _now_ts(),
        'pid': os.getpid(),
        'host': socket.gethostname(),
    }
    provider = os.environ.get('AGENT_PROVIDER')
    if provider:
        payload['provider'] = provider
    model = os.environ.get('AGENT_MODEL')
    if model:
        payload['model'] = model
    capabilities = os.environ.get('AGENT_CAPABILITIES')
    if capabilities:
        payload['capabilities'] = capabilities
    path = agents_dir / '{0}.json'.format(_safe_agent_filename(agent_id))
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')


def _load_agent_heartbeats() -> List[Dict[str, Any]]:
    paths = _paths()
    agents_dir = paths.base_dir / 'agents'
    if not agents_dir.exists():
        return []
    now = datetime.now(timezone.utc)
    heartbeats: List[Dict[str, Any]] = []
    for path in sorted(agents_dir.glob('*.json')):
        data = _read_json(path) or {}
        agent_id = data.get('agent_id') or path.stem
        ts_raw = data.get('ts') or ''
        parsed = _parse_ts(ts_raw)
        age_seconds = None
        if parsed:
            age_seconds = max(0, int((now - parsed).total_seconds()))
        payload = dict(data)
        payload['agent_id'] = agent_id
        payload['age_seconds'] = age_seconds
        payload['path'] = path
        heartbeats.append(payload)
    heartbeats.sort(key=lambda item: item.get('agent_id') or '')
    return heartbeats


def _safe_agent_filename(agent_id: str) -> str:
    if not agent_id:
        return 'agent'
    safe = []
    for char in agent_id:
        if char.isalnum() or char in ('-', '_', '.'):
            safe.append(char)
        else:
            safe.append('_')
    return ''.join(safe) or 'agent'
