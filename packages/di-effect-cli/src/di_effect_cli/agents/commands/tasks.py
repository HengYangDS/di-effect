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


def run_task_add(args: SimpleNamespace) -> int:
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
    commit_type = str(getattr(args, 'commit_type', '') or '')
    goal = str(getattr(args, 'goal', '') or '').strip()
    acceptance = _normalize_acceptance(getattr(args, 'acceptance', None))
    owner = str(getattr(args, 'owner', '') or '').strip()
    try:
        risk_budget = risk_budget_option(getattr(args, 'risk_budget', None))
    except typer.BadParameter as exc:
        return fail(str(exc))
    contract_error = _task_contract_error(
        goal=goal,
        acceptance=acceptance,
        risk_budget=risk_budget,
        owner=owner,
    )
    if contract_error:
        return fail(contract_error)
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
        'goal': goal,
        'acceptance': acceptance,
        'risk_budget': risk_budget,
        'owner': owner,
    }
    if commit_type:
        event['commit_type'] = commit_type
    append_event(event)
    sync_board()
    return 0


def run_task_update(args: SimpleNamespace) -> int:  # noqa: C901, PLR0911, PLR0912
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
    if not task_exists(args.task_id):
        return fail('Task not found. Use task add first.')
    files: List[str] = []
    commit_type_provided = getattr(args, 'commit_type', None) is not None
    goal_provided = getattr(args, 'goal', None) is not None
    acceptance_provided = getattr(args, 'acceptance', None) is not None
    risk_budget_provided = getattr(args, 'risk_budget', None) is not None
    owner_provided = getattr(args, 'owner', None) is not None
    goal = str(getattr(args, 'goal', '') or '').strip() if goal_provided else ''
    acceptance = (
        _normalize_acceptance(getattr(args, 'acceptance', None)) if acceptance_provided else []
    )
    owner = str(getattr(args, 'owner', '') or '').strip() if owner_provided else ''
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
        or owner_provided
        or files_changed
        or args.priority is not None
        or commit_type_provided
    ):
        return fail(
            'No updates provided. Use --title, --scope, --goal, --acceptance, '
            '--risk-budget, --owner, --type, or --files.'
        )
    if goal_provided and not goal:
        return fail('Goal cannot be empty when --goal is provided.')
    if acceptance_provided and not acceptance:
        return fail('Acceptance cannot be empty when --acceptance is provided.')
    if risk_budget_provided and not risk_budget:
        return fail('Risk budget cannot be empty when --risk-budget is provided.')
    if owner_provided and not owner:
        return fail('Owner cannot be empty when --owner is provided.')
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
    if owner_provided:
        event['owner'] = owner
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
                'state_projection': state_projection_counts(projection),
            },
            'tasks': [
                _status_task_payload(tasks[task_id], claims.get(task_id), projection.get(task_id))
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


def _status_task_payload(task: Dict, claim: Optional[Dict], projected: Optional[Dict]) -> Dict:
    payload = {
        'task_id': task.get('id') or '',
        'title': task.get('title') or '',
        'status': task.get('status') or 'next',
        'scope': task.get('scope') or '',
        'priority': int(task.get('priority') or 0),
        'files': list(task.get('files') or []),
    }
    if claim:
        payload['claim'] = {
            'agent': claim.get('agent') or 'unknown',
            'stale': bool(claim.get('stale')),
            'ttl_minutes': int(claim.get('ttl_minutes') or 0),
        }
    else:
        payload['claim'] = None
    payload['state_projection'] = projected or {}
    return payload


def _task_contract_error(
    *,
    goal: str,
    acceptance: List[str],
    risk_budget: object,
    owner: str,
) -> str:
    if not goal:
        return 'Missing required field: --goal'
    if not acceptance:
        return 'Missing required field: --acceptance'
    if not risk_budget:
        return 'Missing required field: --risk-budget'
    if not owner:
        return 'Missing required field: --owner'
    return ''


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
