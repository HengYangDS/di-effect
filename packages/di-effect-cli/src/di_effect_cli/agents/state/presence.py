"""Control-plane agent presence helpers.

Responsibility: Read and write control-plane agent heartbeat metadata.
Usage: Call write_agent_heartbeat() during pulse and load_agent_heartbeats() for board rendering.
Boundary: Only touches heartbeat files; no scheduling or task logic.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import socket
from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Dict
from typing import List

from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.core.time import parse_ts
from di_effect_cli.agents.core.worktree import current_checkout_metadata
from di_effect_cli.agents.io.json import read_json
from di_effect_cli.agents.io.json import write_json
from di_effect_cli.agents.io.paths import get_paths

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_agent_heartbeats',
    'write_agent_heartbeat',
]

# ============================================================================
# Public API
# ============================================================================


def write_agent_heartbeat(agent_id: str) -> None:
    """Write a control-plane heartbeat file for the agent.

    Args:
        agent_id (str): Agent identifier to record.
    """
    paths = get_paths()
    agents_dir = paths.base_dir / 'agents'
    agents_dir.mkdir(parents=True, exist_ok=True)
    payload: Dict[str, Any] = {
        'agent_id': agent_id,
        'ts': now_ts(),
        'pid': os.getpid(),
        'host': socket.gethostname(),
    }
    payload.update(current_checkout_metadata())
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
    write_json(path, payload)


def load_agent_heartbeats() -> List[Dict[str, Any]]:
    """Load heartbeat metadata from all known agents.

    Returns:
        List[Dict[str, Any]]: Heartbeat payloads with age metadata.
    """
    paths = get_paths()
    agents_dir = paths.base_dir / 'agents'
    if not agents_dir.exists():
        return []
    now = datetime.now(timezone.utc)
    heartbeats: List[Dict[str, Any]] = []
    for path in sorted(agents_dir.glob('*.json')):
        data = read_json(path) or {}
        agent_id = data.get('agent_id') or path.stem
        ts_raw = data.get('ts') or ''
        parsed = parse_ts(ts_raw)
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


# ============================================================================
# Private Helpers
# ============================================================================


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
