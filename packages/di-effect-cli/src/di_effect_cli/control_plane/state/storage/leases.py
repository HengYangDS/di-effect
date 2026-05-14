"""Control-plane lease handling.

Responsibility: Load and refresh task lease records used by control-plane coordination.
Usage: Call load_leases() for current leases and leases_for_agent() for filtering.
Boundary: Does not enforce lease-acquire command policy; only reads and updates lease files.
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

from di_effect_cli.control_plane.core.constants import DEFAULT_LEASE_TTL_MIN
from di_effect_cli.control_plane.core.time import now_ts
from di_effect_cli.control_plane.core.worktree import current_checkout_metadata
from di_effect_cli.control_plane.core.worktree import require_checkout_single_writer
from di_effect_cli.control_plane.io.json import read_json
from di_effect_cli.control_plane.io.json import write_json
from di_effect_cli.control_plane.io.paths import resolve_runtime_paths
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import collapsed_text_token
from di_effect_tooling.repo.control_plane.checkout import apply_checkout_metadata
from di_effect_tooling.repo.control_plane.checkout import canonical_checkout_metadata
from di_effect_tooling.repo.task_execution.store.registry import current_executions_by_task
from di_effect_tooling.repo.task_execution.store.registry import load_executions

# ============================================================================
# Public API
# ============================================================================


def load_leases(
    *,
    paths: Optional[object] = None,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
    task_executions: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Dict]:
    """Load task leases from the control-plane leases directory."""
    leases: Dict[str, Dict] = {}
    runtime_paths = resolve_runtime_paths(paths)
    leases_dir = runtime_paths.leases_dir
    if not leases_dir.exists():
        return leases
    execution_records = (
        executions
        if executions is not None
        else load_executions(store=runtime_paths.execution_store)
    )
    current_task_executions = (
        task_executions
        if task_executions is not None
        else current_executions_by_task(executions=execution_records)
    )
    for path in sorted(leases_dir.glob('*.lock')):
        data = read_json(path) or {}
        checkout_metadata = canonical_checkout_metadata(data)
        task_id = data.get('task_id') or path.stem
        agent = data.get('agent') or 'unknown'
        ttl = int(data.get('ttl_minutes') or DEFAULT_LEASE_TTL_MIN)
        raw_force_override_reasons = data.get('force_override_reasons')
        force_override_reasons = (
            text_tokens(raw_force_override_reasons)
            if isinstance(raw_force_override_reasons, list)
            else []
        )
        force_note = collapsed_text_token(data.get('force_note'))
        forced = bool(data.get('forced')) or bool(force_override_reasons)
        takeover = data.get('takeover') if isinstance(data.get('takeover'), dict) else {}
        try:
            age = int(time.time() - path.stat().st_mtime)
        except OSError:
            age = 0
        stale = age > ttl * 60
        execution = current_task_executions.get(task_id) or {}
        lease = {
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
            'forced': forced,
            'force_override_reasons': force_override_reasons,
            'force_note': force_note,
            'takeover': takeover,
            **checkout_metadata,
        }
        lease['primary_matches_expected'] = bool(checkout_metadata.get('primary_matches_expected'))
        lease['expected_checkout_root'] = checkout_metadata.get('expected_checkout_root', '')
        leases[task_id] = lease
    return leases


def leases_for_agent(agent_id: str, leases: Dict[str, Dict]) -> List[Dict]:
    """Return lease records for a specific agent."""
    return [lease for lease in leases.values() if lease.get('agent') == agent_id]


def touch_lease_file(
    path: Path,
    *,
    checkout_metadata: Optional[Dict[str, Any]] = None,
    paths: Optional[object] = None,
    current_agent_id: object = None,
) -> None:
    """Refresh a lease file timestamp and touched field."""
    runtime_paths = resolve_runtime_paths(paths)
    require_checkout_single_writer(
        getattr(runtime_paths, 'root', None) or getattr(runtime_paths, 'checkout_root', None),
        current_agent_id=current_agent_id,
    )
    data = read_json(path) or {}
    data['touched'] = now_ts()
    metadata = checkout_metadata or current_checkout_metadata()
    apply_checkout_metadata(data, metadata)
    write_json(path, data)
    with suppress(OSError):
        os.utime(str(path), None)
