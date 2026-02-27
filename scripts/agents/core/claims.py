"""ACP-2 claim handling."""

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

from scripts.agents.core.constants import DEFAULT_CLAIM_TTL_MIN
from scripts.agents.core.paths import _paths
from scripts.agents.core.time import _now_ts
from scripts.agents.core.utils import _read_json

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_claims_for_agent',
    '_load_claims',
    '_touch_claim_file',
]

# ============================================================================
# Helpers
# ============================================================================


def _load_claims() -> Dict[str, Dict]:
    claims: Dict[str, Dict] = {}
    claims_dir = _paths().claims_dir
    if not claims_dir.exists():
        return claims
    for path in sorted(claims_dir.glob('*.lock')):
        data = _read_json(path) or {}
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


def _claims_for_agent(agent_id: str, claims: Dict[str, Dict]) -> List[Dict]:
    return [claim for claim in claims.values() if claim.get('agent') == agent_id]


def _touch_claim_file(path: Path) -> None:
    data = _read_json(path) or {}
    data['touched'] = _now_ts()
    path.write_text(json.dumps(data, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')
    with suppress(OSError):
        os.utime(str(path), None)
