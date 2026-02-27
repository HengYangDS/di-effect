"""ACP-2 claim handling.

Responsibility: Load and refresh claim leases used by ACP-2 coordination.
Usage: Call load_claims() for current leases and claims_for_agent() for filtering.
Boundary: Does not enforce claim policy; only reads and updates claim files.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import time
from contextlib import suppress
from pathlib import Path
from typing import Dict
from typing import List

from di_effect_cli.agents.core.constants import DEFAULT_CLAIM_TTL_MIN
from di_effect_cli.agents.core.paths import get_paths
from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.core.utils import read_json

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'claims_for_agent',
    'load_claims',
    'touch_claim_file',
]

# ============================================================================
# Public API
# ============================================================================


def load_claims() -> Dict[str, Dict]:
    """Load claim leases from the ACP-2 claims directory.

    Returns:
        Dict[str, Dict]: Mapping of task id to claim metadata.
    """
    claims: Dict[str, Dict] = {}
    claims_dir = get_paths().claims_dir
    if not claims_dir.exists():
        return claims
    for path in sorted(claims_dir.glob('*.lock')):
        data = read_json(path) or {}
        task_id = data.get('task_id') or path.stem
        agent = data.get('agent') or 'unknown'
        ttl = int(data.get('ttl_minutes') or DEFAULT_CLAIM_TTL_MIN)
        try:
            age = int(time.time() - path.stat().st_mtime)
        except OSError:
            age = 0
        stale = age > ttl * 60
        claims[task_id] = {
            'task_id': task_id,
            'agent': agent,
            'ttl_minutes': ttl,
            'age_seconds': age,
            'stale': stale,
            'path': path,
        }
    return claims


def claims_for_agent(agent_id: str, claims: Dict[str, Dict]) -> List[Dict]:
    """Return claim records for a specific agent.

    Args:
        agent_id (str): Agent identifier to filter on.
        claims (Dict[str, Dict]): Claim mapping.

    Returns:
        List[Dict]: Claims owned by the agent.
    """
    return [claim for claim in claims.values() if claim.get('agent') == agent_id]


def touch_claim_file(path: Path) -> None:
    """Refresh a claim file timestamp and touched field.

    Args:
        path (Path): Claim file path to update.
    """
    data = read_json(path) or {}
    data['touched'] = now_ts()
    path.write_text(json.dumps(data, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')
    with suppress(OSError):
        os.utime(str(path), None)
