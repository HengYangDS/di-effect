"""ACP-2 task commands."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from scripts.agents.core.board import _sync_board
from scripts.agents.core.claims import _claims_for_agent
from scripts.agents.core.claims import _load_claims
from scripts.agents.core.events import _append_event
from scripts.agents.core.events import _load_events
from scripts.agents.core.files import _merge_files
from scripts.agents.core.files import _normalize_files
from scripts.agents.core.git import _git_status_files
from scripts.agents.core.paths import _ensure_layout
from scripts.agents.core.paths import _paths
from scripts.agents.core.state import _build_state
from scripts.agents.core.state import _task_exists
from scripts.agents.core.utils import _fail
from scripts.agents.core.utils import _get_agent_id
from scripts.agents.core.utils import _validate_task_id

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_cmd_init',
    '_cmd_task_add',
    '_cmd_task_update',
    '_cmd_move',
    '_cmd_files',
    '_cmd_sync',
    '_cmd_status',
]

# ============================================================================
# Helpers
# ============================================================================


def _cmd_init(_args) -> int:
    _ensure_layout()
    _sync_board()
    return 0


def _cmd_task_add(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    tasks, _ = _build_state(_load_events())
    if args.task_id in tasks:
        return _fail('Task already exists. Use task update instead.')
    files = _normalize_files(args.files)
    if args.files_from_git:
        files = _merge_files(files, _git_status_files())
    event = {
        'type': 'task.add',
        'agent': agent_id,
        'task_id': args.task_id,
        'title': args.title,
        'status': args.status,
        'scope': args.scope,
        'priority': args.priority,
        'files': files,
    }
    _append_event(event)
    _sync_board()
    return 0


def _cmd_task_update(args) -> int:  # noqa: C901
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if not _task_exists(args.task_id):
        return _fail('Task not found. Use task add first.')
    files: List[str] = []
    files_changed = False
    if args.files_from_git:
        files = _merge_files(files, _git_status_files())
        files_changed = True
    if args.files:
        files = _merge_files(files, _normalize_files(args.files))
        files_changed = True
    if not (args.title or args.scope or files_changed or args.priority is not None):
        return _fail('No updates provided. Use --title, --scope, or --files.')
    event = {
        'type': 'task.update',
        'agent': agent_id,
        'task_id': args.task_id,
    }
    if args.title:
        event['title'] = args.title
    if args.scope is not None:
        event['scope'] = args.scope
    if args.priority is not None:
        event['priority'] = args.priority
    if files_changed:
        event['files'] = files
    _append_event(event)
    _sync_board()
    return 0


def _cmd_move(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if not _task_exists(args.task_id):
        return _fail('Task not found. Use task add first.')
    event = {
        'type': 'task.move',
        'agent': agent_id,
        'task_id': args.task_id,
        'status': args.status,
    }
    if args.reason:
        event['reason'] = args.reason
    _append_event(event)
    _sync_board()
    return 0


def _cmd_files(args) -> int:  # noqa: C901, PLR0911
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    tasks, _ = _build_state(_load_events())
    claims = _load_claims()
    target_task_ids: List[str] = []
    if args.task_id:
        target_task_ids = [args.task_id]
    else:
        agent_claims = _claims_for_agent(agent_id, claims)
        if not agent_claims:
            return _fail('No claims found for agent {0}.'.format(agent_id))
        if not args.all and len(agent_claims) > 1:
            summary = ', '.join(sorted([claim['task_id'] for claim in agent_claims]))
            return _fail('Multiple claims found. Use --task or --all. Claims: {0}'.format(summary))
        target_task_ids = [claim['task_id'] for claim in agent_claims]
    if args.from_git and len(target_task_ids) > 1:
        return _fail('Refusing to apply git status files to multiple tasks. Use --task.')
    updated = 0
    for task_id in target_task_ids:
        error = _validate_task_id(task_id)
        if error:
            return _fail(error)
        if task_id not in tasks:
            return _fail('Task {0} not found. Use task add first.'.format(task_id))
        claim = claims.get(task_id)
        if claim and claim.get('agent') != agent_id and not args.force:
            return _fail(
                'Task {0} is claimed by {1}. Use --force to proceed.'.format(
                    task_id,
                    claim.get('agent'),
                )
            )
        if claim and claim.get('stale') and not args.force:
            return _fail('Claim for {0} is stale. Use --force to proceed.'.format(task_id))
        files = _normalize_files(args.files)
        if args.from_git:
            files = _merge_files(files, _git_status_files())
        if not files:
            return _fail('No files to record. Provide --files or use --from-git.')
        existing = tasks[task_id].get('files') or []
        files = _merge_files(existing, files)
        event = {
            'type': 'task.update',
            'agent': agent_id,
            'task_id': task_id,
            'files': files,
        }
        _append_event(event)
        updated += 1
    _sync_board()
    if not args.quiet:
        print('Updated files for {0} task(s).'.format(updated))
    return 0


def _cmd_sync(_args) -> int:
    _sync_board()
    return 0


def _cmd_status(_args) -> int:
    _sync_board()
    board_file = _paths().board_file
    if board_file.exists():
        print(board_file.read_text(encoding='utf-8'))
    return 0
