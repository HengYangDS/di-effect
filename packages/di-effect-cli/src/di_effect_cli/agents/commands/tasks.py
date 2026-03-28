"""Control-plane task command handlers.

Responsibility: Implement control-plane task CRUD and file sync command behavior.
Usage: Call run_task_add/run_task_update/run_files from CLI wiring.
Boundary: Delegates persistence to state/io helpers; no CLI registration.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.agents.commands.validators import risk_budget_option
from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import validate_task_id
from di_effect_cli.agents.core.time import parse_ts
from di_effect_cli.agents.git.status import git_status_files
from di_effect_cli.agents.io.files import merge_files
from di_effect_cli.agents.io.files import normalize_files
from di_effect_cli.agents.io.output import emit_json
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import claims_for_agent
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.coordination import build_coordination_state
from di_effect_cli.agents.state.events import append_event
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.projection import build_state_projection
from di_effect_cli.agents.state.projection import state_projection_counts
from di_effect_cli.agents.state.tasks import build_state
from di_effect_cli.agents.state.tasks import status_counts
from di_effect_cli.agents.state.tasks import task_exists
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.cli.runtime import typer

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
    """Initialize the control-plane layout and board.

    Args:
        _args (SimpleNamespace): Parsed CLI arguments (unused).

    Returns:
        int: Exit code.
    """
    ensure_layout()
    sync_board()
    return 0


def run_task_add(args: SimpleNamespace) -> int:  # noqa: C901
    """Add a new control-plane task.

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
    shared_files = normalize_files(getattr(args, 'shared_files', ''))
    shared_file_owner_task_id = str(getattr(args, 'shared_file_owner_task_id', '') or '').strip()
    commit_cadence_minutes = int(getattr(args, 'commit_cadence_minutes', 0) or 0)
    commit_type = str(getattr(args, 'commit_type', '') or '')
    goal = str(getattr(args, 'goal', '') or '').strip()
    acceptance = _normalize_acceptance(getattr(args, 'acceptance', None))
    responsible_agent_id = _args_responsible_agent_id(args)
    try:
        risk_budget = risk_budget_option(getattr(args, 'risk_budget', None))
    except typer.BadParameter as exc:
        return fail(str(exc))
    contract_error = _task_contract_error(
        goal=goal,
        acceptance=acceptance,
        risk_budget=risk_budget,
        responsible_agent_id=responsible_agent_id,
    )
    if contract_error:
        return fail(contract_error)
    if args.files_from_git:
        files = merge_files(files, git_status_files())
    coordination_error = _shared_coordination_error(
        files=files,
        shared_files=shared_files,
        shared_file_owner_task_id=shared_file_owner_task_id,
    )
    if coordination_error:
        return fail(coordination_error)
    event = {
        'type': 'task.add',
        'agent': agent_id,
        'task_id': args.task_id,
        'title': args.title,
        'status': args.status,
        'scope': args.scope,
        'priority': args.priority,
        'files': files,
        'goal': goal,
        'acceptance': acceptance,
        'risk_budget': risk_budget,
        'responsible_agent_id': responsible_agent_id,
    }
    if commit_type:
        event['commit_type'] = commit_type
    if shared_files:
        event['shared_files'] = shared_files
    if shared_file_owner_task_id:
        event['shared_file_owner_task_id'] = shared_file_owner_task_id
    if commit_cadence_minutes:
        event['commit_cadence_minutes'] = commit_cadence_minutes
    append_event(event)
    sync_board()
    return 0


def run_task_update(args: SimpleNamespace) -> int:  # noqa: C901, PLR0911, PLR0912, PLR0915
    """Update an existing control-plane task.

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
    current_tasks, _ = build_state(load_events())
    current_task = current_tasks.get(args.task_id) or {}
    if not current_task and not task_exists(args.task_id):
        return fail('Task not found. Use task add first.')
    files: List[str] = []
    commit_type_provided = getattr(args, 'commit_type', None) is not None
    goal_provided = getattr(args, 'goal', None) is not None
    acceptance_provided = getattr(args, 'acceptance', None) is not None
    risk_budget_provided = getattr(args, 'risk_budget', None) is not None
    responsible_agent_id_provided = _responsible_agent_id_option_provided(args)
    shared_files_provided = getattr(args, 'shared_files', None) is not None
    shared_file_owner_task_id_provided = (
        getattr(args, 'shared_file_owner_task_id', None) is not None
    )
    commit_cadence_minutes_provided = getattr(args, 'commit_cadence_minutes', None) is not None
    goal = str(getattr(args, 'goal', '') or '').strip() if goal_provided else ''
    acceptance = (
        _normalize_acceptance(getattr(args, 'acceptance', None)) if acceptance_provided else []
    )
    responsible_agent_id = (
        _args_responsible_agent_id(args)
        if responsible_agent_id_provided
        else _task_responsible_agent_id(current_task)
    )
    shared_files = (
        normalize_files(getattr(args, 'shared_files', None))
        if shared_files_provided
        else list(current_task.get('shared_files') or [])
    )
    shared_file_owner_task_id = (
        str(getattr(args, 'shared_file_owner_task_id', '') or '').strip()
        if shared_file_owner_task_id_provided
        else str(current_task.get('shared_file_owner_task_id') or '').strip()
    )
    commit_cadence_minutes = (
        int(getattr(args, 'commit_cadence_minutes', 0) or 0)
        if commit_cadence_minutes_provided
        else int(current_task.get('commit_cadence_minutes') or 0)
    )
    try:
        risk_budget = risk_budget_option(getattr(args, 'risk_budget', None))
    except typer.BadParameter as exc:
        return fail(str(exc))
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
        or goal_provided
        or acceptance_provided
        or risk_budget_provided
        or responsible_agent_id_provided
        or shared_files_provided
        or shared_file_owner_task_id_provided
        or commit_cadence_minutes_provided
        or files_changed
        or args.priority is not None
        or commit_type_provided
    ):
        return fail(
            'No updates provided. Use --title, --scope, --goal, --acceptance, '
            '--risk-budget, --responsible-agent-id, --type, --files, --shared-files, '
            '--shared-file-owner-task-id, or --commit-cadence-minutes.'
        )
    if goal_provided and not goal:
        return fail('Goal cannot be empty when --goal is provided.')
    if acceptance_provided and not acceptance:
        return fail('Acceptance cannot be empty when --acceptance is provided.')
    if risk_budget_provided and not risk_budget:
        return fail('Risk budget cannot be empty when --risk-budget is provided.')
    if responsible_agent_id_provided and not responsible_agent_id:
        return fail(
            'Responsible agent id cannot be empty when --responsible-agent-id or deprecated --owner is provided.'
        )
    if shared_files_provided and not shared_files:
        return fail('Shared files cannot be empty when --shared-files is provided.')
    if shared_file_owner_task_id_provided and not shared_file_owner_task_id:
        return fail(
            'Shared-file owner task id cannot be empty when --shared-file-owner-task-id is provided.'
        )
    combined_files = files if files_changed else list(current_task.get('files') or [])
    coordination_error = _shared_coordination_error(
        files=combined_files,
        shared_files=shared_files,
        shared_file_owner_task_id=shared_file_owner_task_id,
    )
    if coordination_error:
        return fail(coordination_error)
    event = {
        'type': 'task.update',
        'agent': agent_id,
        'task_id': args.task_id,
    }
    if args.title:
        event['title'] = args.title
    if args.scope is not None:
        event['scope'] = args.scope
    if goal_provided:
        event['goal'] = goal
    if acceptance_provided:
        event['acceptance'] = acceptance
    if risk_budget_provided:
        event['risk_budget'] = risk_budget
    if responsible_agent_id_provided:
        event['responsible_agent_id'] = responsible_agent_id
    if shared_files_provided:
        event['shared_files'] = shared_files
    if shared_file_owner_task_id_provided:
        event['shared_file_owner_task_id'] = shared_file_owner_task_id
    if commit_cadence_minutes_provided:
        event['commit_cadence_minutes'] = commit_cadence_minutes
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
    """Move a task to a new control-plane status.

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
        _emit_task_report(
            'Task Files Updated',
            rows=[('Tasks updated', updated), ('Requested tasks', len(target_task_ids))],
            bullets=sorted(target_task_ids),
        )
    return 0


def run_sync(_args: SimpleNamespace) -> int:
    """Regenerate the control-plane board view.

    Args:
        _args (SimpleNamespace): Parsed CLI arguments (unused).

    Returns:
        int: Exit code.
    """
    sync_board()
    return 0


def run_status(args: SimpleNamespace) -> int:
    """Print the current control-plane board view.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Exit code.
    """
    sync_board()
    json_lines = bool(getattr(args, 'json_lines', False))
    json_output = bool(getattr(args, 'json', False) or json_lines)
    if json_output:
        events = load_events()
        tasks, _ = build_state(events)
        claims = load_claims()
        coordination = build_coordination_state(tasks, claims)
        projection = build_state_projection(tasks, claims, events)
        counts = status_counts(tasks)
        payload = {
            'summary': {
                'total': sum(counts.values()),
                'now': counts['now'],
                'next': counts['next'],
                'blocked': counts['blocked'],
                'done': counts['done'],
                'claims': len(claims),
                'stale_claims': len([claim for claim in claims.values() if claim.get('stale')]),
                'coordination_warnings': len(coordination['warnings']),
                'state_projection': state_projection_counts(projection),
            },
            'tasks': [
                _status_task_payload(
                    tasks[task_id],
                    claims.get(task_id),
                    projection.get(task_id),
                    coordination['tasks'].get(task_id),
                )
                for task_id in sorted(tasks)
            ],
        }
        emit_json(payload, json_lines=json_lines)
        return 0
    board_file = get_paths().board_file
    if board_file.exists():
        emit_line(board_file.read_text(encoding='utf-8'), stream=sys.stdout)
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _args_responsible_agent_id(args: SimpleNamespace) -> str:
    """Return the live task field while tolerating the deprecated CLI alias.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        str: Preferred responsible-agent identifier.
    """
    return str(getattr(args, 'responsible_agent_id', getattr(args, 'owner', '')) or '').strip()


def _responsible_agent_id_option_provided(args: SimpleNamespace) -> bool:
    """Return whether the live flag or deprecated CLI alias was provided.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        bool: True when either responsible-agent option is present.
    """
    return (
        getattr(args, 'responsible_agent_id', None) is not None
        or getattr(args, 'owner', None) is not None
    )


def _task_responsible_agent_id(task: Dict) -> str:
    """Return the live task field while tolerating pre-migration snapshots.

    Args:
        task (Dict): Task payload from control-plane state.

    Returns:
        str: Preferred responsible-agent identifier from stored task state.
    """
    return str(task.get('responsible_agent_id') or task.get('owner') or '').strip()


def _normalize_acceptance(value: object) -> List[str]:
    if value is None:
        return []
    candidates: List[str] = []
    if isinstance(value, str):
        candidates = [value]
    elif isinstance(value, (list, tuple)):
        candidates = [str(item) for item in value]
    else:
        candidates = [str(value)]
    normalized: List[str] = []
    seen = set()
    for item in candidates:
        for line in item.replace('\r', '\n').split('\n'):
            for token in line.split(','):
                criterion = token.strip()
                if not criterion or criterion in seen:
                    continue
                normalized.append(criterion)
                seen.add(criterion)
    return normalized


def _status_task_payload(
    task: Dict,
    claim: Optional[Dict],
    projected: Optional[Dict],
    coordination: Optional[Dict],
) -> Dict:
    payload = {
        'task_id': task.get('id') or '',
        'title': task.get('title') or '',
        'status': task.get('status') or 'next',
        'scope': task.get('scope') or '',
        'priority': int(task.get('priority') or 0),
        'files': list(task.get('files') or []),
        'shared_files': list(task.get('shared_files') or []),
        'responsible_agent_id': _task_responsible_agent_id(task),
        'shared_file_owner_task_id': task.get('shared_file_owner_task_id') or '',
        'commit_cadence_minutes': int(task.get('commit_cadence_minutes') or 0),
        'last_commit_ts': task.get('last_commit_ts'),
        'last_push_ts': task.get('last_push_ts'),
        'push_pending': _push_pending(task),
    }
    if claim:
        payload['claim'] = {
            'agent': claim.get('agent') or 'unknown',
            'stale': bool(claim.get('stale')),
            'ttl_minutes': int(claim.get('ttl_minutes') or 0),
        }
    else:
        payload['claim'] = None
    payload['coordination'] = coordination or {}
    payload['state_projection'] = projected or {}
    return payload


def _task_contract_error(
    *,
    goal: str,
    acceptance: List[str],
    risk_budget: object,
    responsible_agent_id: str,
) -> str:
    if not goal:
        return 'Missing required field: --goal'
    if not acceptance:
        return 'Missing required field: --acceptance'
    if not risk_budget:
        return 'Missing required field: --risk-budget'
    if not responsible_agent_id:
        return 'Missing required field: --responsible-agent-id'
    return ''


def _shared_coordination_error(
    *,
    files: List[str],
    shared_files: List[str],
    shared_file_owner_task_id: str,
) -> str:
    if shared_file_owner_task_id:
        error = validate_task_id(shared_file_owner_task_id)
        if error:
            return 'Invalid shared-file owner task id. {0}'.format(error)
    if shared_files and not shared_file_owner_task_id:
        return 'Shared files require --shared-file-owner-task-id.'
    if shared_file_owner_task_id and not shared_files:
        return 'Shared-file owner task id requires --shared-files.'
    if not shared_files:
        return ''
    file_set = set(files)
    outside = [path for path in shared_files if path and path not in file_set]
    if outside:
        return 'Shared files must be a subset of task.files: {0}.'.format(', '.join(outside))
    return ''


def _push_pending(task: Dict) -> bool:
    last_commit = parse_ts(task.get('last_commit_ts'))
    if not last_commit:
        return False
    last_push = parse_ts(task.get('last_push_ts'))
    if not last_push:
        return True
    return last_commit > last_push


def _emit_task_report(
    title: str,
    *,
    rows: Optional[List[Tuple[str, object]]] = None,
    bullets: Optional[List[str]] = None,
) -> None:
    """Emit a human-facing task report to stdout.

    Args:
        title (str): Report title.
        rows (Optional[List[Tuple[str, object]]]): Summary key/value rows.
        bullets (Optional[List[str]]): Task bullets rendered in the report.
    """
    sections = []
    if rows:
        sections.append(render_section('Summary', rows=rows))
    if bullets:
        sections.append(render_section('Tasks', bullets=bullets))
    emit_report(render_report(title, sections))
