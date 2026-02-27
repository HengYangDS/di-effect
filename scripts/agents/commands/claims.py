"""ACP-2 claim commands."""

# ============================================================================
# Imports
# ============================================================================

import json
import time
from pathlib import Path
from typing import Dict

from scripts.agents.core.board import _sync_board
from scripts.agents.core.claims import _touch_claim_file
from scripts.agents.core.constants import DEFAULT_CLAIM_TTL_MIN
from scripts.agents.core.events import _append_event
from scripts.agents.core.git import _git_status_files
from scripts.agents.core.paths import _ensure_layout
from scripts.agents.core.paths import _paths
from scripts.agents.core.state import _task_exists
from scripts.agents.core.time import _now_ts
from scripts.agents.core.utils import _fail
from scripts.agents.core.utils import _get_agent_id
from scripts.agents.core.utils import _read_json
from scripts.agents.core.utils import _validate_task_id

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_claim_task',
    '_cmd_claim',
    '_cmd_release',
    '_cmd_note',
    '_cmd_touch',
    '_release_task',
]

# ============================================================================
# Public API
# ============================================================================


def _claim_task(task_id: str, agent_id: str, ttl_min: int, force: bool) -> int:
    _ensure_layout()
    claim_path = _paths().claims_dir / '{0}.lock'.format(task_id)
    if claim_path.exists():
        data = _read_json(claim_path) or {}
        if not force:
            return _fail('Task already claimed. Use --force only for stale claims.')
        if not _claim_is_stale(claim_path, data):
            return _fail('Claim is active. Takeover allowed only for stale claims.')
        try:
            claim_path.unlink()
        except OSError:
            return _fail('Failed to remove stale claim.')
    claim = {
        'task_id': task_id,
        'agent': agent_id,
        'created': _now_ts(),
        'touched': _now_ts(),
        'ttl_minutes': ttl_min,
    }
    try:
        with claim_path.open('x', encoding='utf-8') as handle:
            handle.write(json.dumps(claim, ensure_ascii=True, indent=2) + '\n')
    except FileExistsError:
        return _fail('Task already claimed.')
    _append_event(
        {
            'type': 'claim',
            'agent': agent_id,
            'task_id': task_id,
            'ttl_minutes': ttl_min,
        }
    )
    _sync_board()
    return 0


def _release_task(task_id: str, agent_id: str, status: str) -> int:
    claim_path = _paths().claims_dir / '{0}.lock'.format(task_id)
    if not claim_path.exists():
        return _fail('Claim not found.')
    try:
        claim_path.unlink()
    except OSError:
        return _fail('Failed to release claim.')
    event = {
        'type': 'release',
        'agent': agent_id,
        'task_id': task_id,
        'status': status,
    }
    _append_event(event)
    _sync_board()
    return 0


def _cmd_claim(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if not _task_exists(args.task_id):
        return _fail('Task not found. Use task add first.')
    result = _claim_task(args.task_id, agent_id, args.ttl_min, args.force)
    if result != 0 or not args.sync_files:
        return result
    files = _git_status_files()
    if not files:
        print('No git status files found for sync.')
        return result
    event = {
        'type': 'task.update',
        'agent': agent_id,
        'task_id': args.task_id,
        'files': files,
    }
    _append_event(event)
    _sync_board()
    return result


def _cmd_release(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    return _release_task(args.task_id, agent_id, args.status)


def _cmd_note(args) -> int:
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    event = {
        'type': 'note',
        'agent': agent_id,
        'message': args.message,
    }
    if args.task_id:
        event['task_id'] = args.task_id
    _append_event(event)
    _sync_board()
    return 0


def _cmd_touch(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    claim_path = _paths().claims_dir / '{0}.lock'.format(args.task_id)
    if not claim_path.exists():
        return _fail('Claim not found.')
    try:
        _touch_claim_file(claim_path)
    except OSError:
        return _fail('Failed to touch claim.')
    _append_event(
        {
            'type': 'note',
            'agent': _get_agent_id(args) or 'unknown',
            'task_id': args.task_id,
            'message': 'touched claim',
        }
    )
    _sync_board()
    return 0


def _claim_is_stale(path: Path, data: Dict) -> bool:
    ttl = int(data.get('ttl_minutes') or DEFAULT_CLAIM_TTL_MIN)
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > ttl * 60
