"""Control-plane claim handling.

Responsibility: Load and refresh claim leases used by control-plane coordination.
Usage: Call load_claims() for current leases and claims_for_agent() for filtering.
Boundary: Does not enforce claim policy; only reads and updates claim files.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from contextlib import suppress
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.core.constants import DEFAULT_CLAIM_TTL_MIN
from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.core.worktree import current_checkout_metadata
from di_effect_cli.agents.io.json import read_json
from di_effect_cli.agents.io.json import write_json
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.executions import current_execution_for_task
from di_effect_cli.agents.state.executions import load_executions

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
    """Load claim leases from the control-plane claims directory.

    Returns:
        Dict[str, Dict]: Mapping of task id to claim metadata.
    """
    claims: Dict[str, Dict] = {}
    claims_dir = get_paths().claims_dir
    if not claims_dir.exists():
        return claims
    executions = load_executions()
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
        execution = current_execution_for_task(task_id, executions=executions) or {}
        claims[task_id] = {
            'task_id': task_id,
            'agent': agent,
            'ttl_minutes': ttl,
            'age_seconds': age,
            'stale': stale,
            'path': path,
            'execution_id': str(
                data.get('execution_id') or execution.get('execution_id') or ''
            ).strip(),
            'execution_disposition': str(
                data.get('execution_disposition') or execution.get('disposition') or ''
            ).strip(),
            'task_branch': str(data.get('task_branch') or '').strip(),
            'checkout_root': str(
                data.get('checkout_root') or data.get('worktree_root') or ''
            ).strip(),
            'checkout_branch': str(data.get('checkout_branch') or data.get('branch') or '').strip(),
            'checkout_kind': str(
                data.get('checkout_kind') or data.get('checkout_role') or ''
            ).strip(),
            'primary_root': str(data.get('primary_root') or '').strip(),
            'primary_expected_branch': str(
                data.get('primary_expected_branch') or data.get('expected_primary_branch') or ''
            ).strip(),
            'primary_matches_expected': bool(data.get('primary_matches_expected')),
            'expected_checkout_root': str(data.get('expected_checkout_root') or '').strip(),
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


def touch_claim_file(
    path: Path,
    *,
    checkout_metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """Refresh a claim file timestamp and touched field.

    Args:
        path (Path): Claim file path to update.
        checkout_metadata (Optional[Dict[str, Any]]): Optional checkout metadata refresh payload.
    """
    data = read_json(path) or {}
    data['touched'] = now_ts()
    metadata = checkout_metadata or current_checkout_metadata()
    for key in (
        'checkout_root',
        'checkout_branch',
        'checkout_kind',
        'primary_root',
        'primary_expected_branch',
        'worktree_root',
        'branch',
        'checkout_role',
        'expected_primary_branch',
    ):
        value = metadata.get(key)
        if value is None:
            continue
        data[key] = value
    write_json(path, data)
    with suppress(OSError):
        os.utime(str(path), None)
