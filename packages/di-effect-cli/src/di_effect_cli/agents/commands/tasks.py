"""ACP-2 task command handlers.

Responsibility: Implement ACP-2 task CRUD and file sync command behavior.
Usage: Call run_task_add/run_task_update/run_files from CLI wiring.
Boundary: Delegates persistence to state/io helpers; no CLI registration.
"""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import List

from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import validate_task_id
from di_effect_cli.agents.git.status import git_status_files
from di_effect_cli.agents.io.files import merge_files
from di_effect_cli.agents.io.files import normalize_files
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import claims_for_agent
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.events import append_event
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.tasks import build_state
from di_effect_cli.agents.state.tasks import task_exists
from di_effect_tooling.cli.output import emit_line

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run_files',
    'run_init',
    'run_move',
    'run_status',
    'run_sync',
    'run_task_add',
    'run_task_update',
]

# ============================================================================
# Public API
# ============================================================================


def run_init(_args: SimpleNamespace) -> int:
    """Initialize the ACP-2 layout and board.

    Args:
        _args (SimpleNamespace): Parsed CLI arguments (unused).

    Returns:
        int: Exit code.
    """
    ensure_layout()
    sync_board()
    return 0


def run_task_add(args: SimpleNamespace) -> int:
    """Add a new ACP-2 task.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Exit code.
    """
    error = validate_task_id(args.task_id)
    if error:
        return fail(error)
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    tasks, _ = build_state(load_events())
    if args.task_id in tasks:
        return fail('Task already exists. Use task update instead.')
    files = normalize_files(args.files)
    commit_type = str(getattr(args, 'commit_type', '') or '')
    if args.files_from_git:
        files = merge_files(files, git_status_files())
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
    if commit_type:
        event['commit_type'] = commit_type
    append_event(event)
    sync_board()
    return 0


def run_task_update(args: SimpleNamespace) -> int:  # noqa: C901
    """Update an existing ACP-2 task.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Exit code.
    """
    error = validate_task_id(args.task_id)
    if error:
        return fail(error)
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    if not task_exists(args.task_id):
        return fail('Task not found. Use task add first.')
    files: List[str] = []
    commit_type_provided = getattr(args, 'commit_type', None) is not None
    files_changed = False
    if args.files_from_git:
        files = merge_files(files, git_status_files())
        files_changed = True
    if args.files:
        files = merge_files(files, normalize_files(args.files))
        files_changed = True
    if not (
        args.title
        or args.scope
        or files_changed
        or args.priority is not None
        or commit_type_provided
    ):
        return fail('No updates provided. Use --title, --scope, --type, or --files.')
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
    if commit_type_provided:
        event['commit_type'] = str(args.commit_type or '')
    if files_changed:
        event['files'] = files
    append_event(event)
    sync_board()
    return 0


def run_move(args: SimpleNamespace) -> int:
    """Move a task to a new ACP-2 status.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Exit code.
    """
    error = validate_task_id(args.task_id)
    if error:
        return fail(error)
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    if not task_exists(args.task_id):
        return fail('Task not found. Use task add first.')
    event = {
        'type': 'task.move',
        'agent': agent_id,
        'task_id': args.task_id,
        'status': args.status,
    }
    if args.reason:
        event['reason'] = args.reason
    append_event(event)
    sync_board()
    return 0


def run_files(args: SimpleNamespace) -> int:  # noqa: C901, PLR0911
    """Sync task file lists from CLI input or git status.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Exit code.
    """
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    tasks, _ = build_state(load_events())
    claims = load_claims()
    target_task_ids: List[str] = []
    if args.task_id:
        target_task_ids = [args.task_id]
    else:
        agent_claims = claims_for_agent(agent_id, claims)
        if not agent_claims:
            return fail('No claims found for agent {0}.'.format(agent_id))
        if not args.all and len(agent_claims) > 1:
            summary = ', '.join(sorted([claim['task_id'] for claim in agent_claims]))
            return fail('Multiple claims found. Use --task or --all. Claims: {0}'.format(summary))
        target_task_ids = [claim['task_id'] for claim in agent_claims]
    if args.from_git and len(target_task_ids) > 1:
        return fail('Refusing to apply git status files to multiple tasks. Use --task.')
    updated = 0
    for task_id in target_task_ids:
        error = validate_task_id(task_id)
        if error:
            return fail(error)
        if task_id not in tasks:
            return fail('Task {0} not found. Use task add first.'.format(task_id))
        claim = claims.get(task_id)
        if claim and claim.get('agent') != agent_id and not args.force:
            return fail(
                'Task {0} is claimed by {1}. Use --force to proceed.'.format(
                    task_id,
                    claim.get('agent'),
                )
            )
        if claim and claim.get('stale') and not args.force:
            return fail('Claim for {0} is stale. Use --force to proceed.'.format(task_id))
        files = normalize_files(args.files)
        if args.from_git:
            files = merge_files(files, git_status_files())
        if not files:
            return fail('No files to record. Provide --files or use --from-git.')
        existing = tasks[task_id].get('files') or []
        files = merge_files(existing, files)
        event = {
            'type': 'task.update',
            'agent': agent_id,
            'task_id': task_id,
            'files': files,
        }
        append_event(event)
        updated += 1
    sync_board()
    if not args.quiet:
        emit_line('Updated files for {0} task(s).'.format(updated))
    return 0


def run_sync(_args: SimpleNamespace) -> int:
    """Regenerate the ACP-2 board view.

    Args:
        _args (SimpleNamespace): Parsed CLI arguments (unused).

    Returns:
        int: Exit code.
    """
    sync_board()
    return 0


def run_status(_args: SimpleNamespace) -> int:
    """Print the current ACP-2 board view.

    Args:
        _args (SimpleNamespace): Parsed CLI arguments (unused).

    Returns:
        int: Exit code.
    """
    sync_board()
    board_file = get_paths().board_file
    if board_file.exists():
        emit_line(board_file.read_text(encoding='utf-8'))
    return 0
