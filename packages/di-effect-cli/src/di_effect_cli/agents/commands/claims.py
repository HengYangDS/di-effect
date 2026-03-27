"""Control-plane claim commands.

Responsibility: Handle claim lifecycle commands and record claim events.
Usage: Called by CLI entrypoints with parsed arguments.
Boundary: Assumes control-plane layout exists and only touches claim state.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.constants import DEFAULT_CLAIM_TTL_MIN
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import validate_task_id
from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.git.status import git_status_files
from di_effect_cli.agents.io.json import read_json
from di_effect_cli.agents.io.json import write_json
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import touch_claim_file
from di_effect_cli.agents.state.events import append_event
from di_effect_cli.agents.state.tasks import task_exists
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'claim_task',
    'release_task',
    'run_claim',
    'run_release',
    'run_note',
    'run_touch',
]

# ============================================================================
# Public API
# ============================================================================


def claim_task(task_id: str, agent_id: str, ttl_min: int, force: bool = False) -> int:
    """Create or take over a claim for a task.

    Args:
        task_id (str): Task identifier to claim.
        agent_id (str): Agent identifier for the claim.
        ttl_min (int): Time-to-live in minutes.
        force (bool): Whether to force takeover of stale claims.

    Returns:
        int: Status code (0 on success).
    """
    ensure_layout()
    claim_path = get_paths().claims_dir / '{0}.lock'.format(task_id)
    if claim_path.exists():
        data = read_json(claim_path) or {}
        if not force:
            return fail('Task already claimed. Use --force only for stale claims.')
        if not _claim_is_stale(claim_path, data):
            return fail('Claim is active. Takeover allowed only for stale claims.')
        try:
            claim_path.unlink()
        except OSError:
            return fail('Failed to remove stale claim.')
    claim = {
        'task_id': task_id,
        'agent': agent_id,
        'created': now_ts(),
        'touched': now_ts(),
        'ttl_minutes': ttl_min,
    }
    try:
        write_json(claim_path, claim, indent=2, mode='x')
    except FileExistsError:
        return fail('Task already claimed.')
    append_event(
        {
            'type': 'claim',
            'agent': agent_id,
            'task_id': task_id,
            'ttl_minutes': ttl_min,
        }
    )
    sync_board()
    return 0


def release_task(task_id: str, agent_id: str, status: str) -> int:
    """Release a claim and emit a release event.

    Args:
        task_id (str): Task identifier to release.
        agent_id (str): Agent identifier releasing the claim.
        status (str): Release status to record.

    Returns:
        int: Status code (0 on success).
    """
    claim_path = get_paths().claims_dir / '{0}.lock'.format(task_id)
    if not claim_path.exists():
        return fail('Claim not found.')
    try:
        claim_path.unlink()
    except OSError:
        return fail('Failed to release claim.')
    event = {
        'type': 'release',
        'agent': agent_id,
        'task_id': task_id,
        'status': status,
    }
    append_event(event)
    sync_board()
    return 0


def run_claim(args: SimpleNamespace) -> int:
    """Handle the CLI claim command.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    error = validate_task_id(args.task_id)
    if error:
        return fail(error)
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    if not task_exists(args.task_id):
        return fail('Task not found. Use task add first.')
    result = claim_task(args.task_id, agent_id, args.ttl_min, force=args.force)
    if result != 0 or not args.sync_files:
        return result
    files = git_status_files()
    if not files:
        _emit_claim_report(
            'Claim Sync',
            rows=[('Task', args.task_id), ('Agent', agent_id)],
            body=['No git status files found for sync.'],
        )
        return result
    event = {
        'type': 'task.update',
        'agent': agent_id,
        'task_id': args.task_id,
        'files': files,
    }
    append_event(event)
    sync_board()
    return result


def run_release(args: SimpleNamespace) -> int:
    """Handle the CLI release command.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    error = validate_task_id(args.task_id)
    if error:
        return fail(error)
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    return release_task(args.task_id, agent_id, args.status)


def run_note(args: SimpleNamespace) -> int:
    """Handle the CLI note command.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    event = {
        'type': 'note',
        'agent': agent_id,
        'message': args.message,
    }
    if args.task_id:
        event['task_id'] = args.task_id
    append_event(event)
    sync_board()
    return 0


def run_touch(args: SimpleNamespace) -> int:
    """Handle the CLI touch command.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    error = validate_task_id(args.task_id)
    if error:
        return fail(error)
    claim_path = get_paths().claims_dir / '{0}.lock'.format(args.task_id)
    if not claim_path.exists():
        return fail('Claim not found.')
    try:
        touch_claim_file(claim_path)
    except OSError:
        return fail('Failed to touch claim.')
    append_event(
        {
            'type': 'note',
            'agent': get_agent_id(args) or 'unknown',
            'task_id': args.task_id,
            'message': 'touched claim',
        }
    )
    sync_board()
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _claim_is_stale(path: Path, data: Dict) -> bool:
    ttl = int(data.get('ttl_minutes') or DEFAULT_CLAIM_TTL_MIN)
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > ttl * 60


def _emit_claim_report(
    title: str,
    *,
    rows: Optional[List[Tuple[str, object]]] = None,
    body: Optional[List[str]] = None,
) -> None:
    """Emit a human-facing claim report to stdout.

    Args:
        title (str): Report title.
        rows (Optional[List[Tuple[str, object]]]): Summary key/value rows.
        body (Optional[List[str]]): Detail lines rendered in the report body.
    """
    sections = []
    if rows:
        sections.append(render_section('Summary', rows=rows))
    if body:
        sections.append(render_section('Details', body=body))
    emit_report(render_report(title, sections))
