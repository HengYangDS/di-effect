"""Control-plane task command handlers.

Responsibility: Implement control-plane task CRUD and file sync command behavior.
Usage: Call run_task_add/run_task_update/run_files from CLI wiring.
Boundary: Delegates persistence to state/io helpers; no CLI registration.
"""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_patch

from di_effect_cli.agents.commands.task_contracts import args_responsible_agent_id
from di_effect_cli.agents.commands.task_contracts import dependency_reference_error
from di_effect_cli.agents.commands.task_contracts import normalize_acceptance
from di_effect_cli.agents.commands.task_contracts import normalize_task_branch_value
from di_effect_cli.agents.commands.task_contracts import responsible_agent_id_option_provided
from di_effect_cli.agents.commands.task_contracts import shared_coordination_error
from di_effect_cli.agents.commands.task_contracts import task_contract_error
from di_effect_cli.agents.commands.task_contracts import task_responsible_agent_id
from di_effect_cli.agents.commands.validators import risk_budget_option
from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import normalize_context_refs
from di_effect_cli.agents.core.identity import normalize_task_ids
from di_effect_cli.agents.core.identity import validate_task_id
from di_effect_cli.agents.git.status import git_status_files
from di_effect_cli.agents.io.files import merge_files
from di_effect_cli.agents.io.files import normalize_files
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import claims_for_agent
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.events import append_event
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.tasks import build_state
from di_effect_cli.agents.state.tasks import task_exists
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_patch
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.cli.runtime import typer

# ============================================================================
# Exports
# ============================================================================

__all__ = ['run_files', 'run_init', 'run_move', 'run_sync', 'run_task_add', 'run_task_update']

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


def run_task_add(args: SimpleNamespace) -> int:  # noqa: C901, PLR0911, PLR0912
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
    try:
        depends_on_task_ids = normalize_task_ids(getattr(args, 'depends_on', None), strict=True)
    except ValueError as exc:
        return fail('Invalid depends-on task id. {0}'.format(exc))
    context_refs = normalize_context_refs(getattr(args, 'context_ref', None))
    shared_files = normalize_files(getattr(args, 'shared_files', ''))
    shared_file_owner_task_id = str(getattr(args, 'shared_file_owner_task_id', '') or '').strip()
    commit_cadence_minutes = int(getattr(args, 'commit_cadence_minutes', 0) or 0)
    commit_type = str(getattr(args, 'commit_type', '') or '')
    kernel_metadata = _task_kernel_metadata(args)
    try:
        task_branch = normalize_task_branch_value(args.task_id, getattr(args, 'task_branch', None))
    except ValueError as exc:
        return fail(str(exc))
    goal = str(getattr(args, 'goal', '') or '').strip()
    reason = str(getattr(args, 'reason', '') or '').strip()
    acceptance = normalize_acceptance(getattr(args, 'acceptance', None))
    responsible_agent_id = args_responsible_agent_id(args)
    try:
        risk_budget = risk_budget_option(getattr(args, 'risk_budget', None))
    except typer.BadParameter as exc:
        return fail(str(exc))
    contract_error = task_contract_error(
        goal=goal,
        acceptance=acceptance,
        risk_budget=risk_budget,
        responsible_agent_id=responsible_agent_id,
    )
    if contract_error:
        return fail(contract_error)
    status_reason_error = _blocked_status_reason_error(status=args.status, reason=reason)
    if status_reason_error:
        return fail(status_reason_error)
    dependency_error = dependency_reference_error(
        task_id=args.task_id,
        depends_on_task_ids=depends_on_task_ids,
        tasks=tasks,
    )
    if dependency_error:
        return fail(dependency_error)
    if args.files_from_git:
        files = merge_files(files, git_status_files())
    coordination_error = shared_coordination_error(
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
        'task_branch': task_branch,
        'goal': goal,
        'acceptance': acceptance,
        'risk_budget': risk_budget,
        'responsible_agent_id': responsible_agent_id,
    }
    if depends_on_task_ids:
        event['depends_on_task_ids'] = depends_on_task_ids
    if context_refs:
        event['context_refs'] = context_refs
    if reason:
        event['reason'] = reason
    if commit_type:
        event['commit_type'] = commit_type
    if shared_files:
        event['shared_files'] = shared_files
    if shared_file_owner_task_id:
        event['shared_file_owner_task_id'] = shared_file_owner_task_id
    if commit_cadence_minutes:
        event['commit_cadence_minutes'] = commit_cadence_minutes
    event.update(kernel_metadata)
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
    task_branch_provided = getattr(args, 'task_branch', None) is not None
    goal_provided = getattr(args, 'goal', None) is not None
    acceptance_provided = getattr(args, 'acceptance', None) is not None
    risk_budget_provided = getattr(args, 'risk_budget', None) is not None
    responsible_agent_id_provided = responsible_agent_id_option_provided(args)
    depends_on_provided = getattr(args, 'depends_on', None) is not None
    context_refs_provided = getattr(args, 'context_ref', None) is not None
    shared_files_provided = getattr(args, 'shared_files', None) is not None
    shared_file_owner_task_id_provided = (
        getattr(args, 'shared_file_owner_task_id', None) is not None
    )
    commit_cadence_minutes_provided = getattr(args, 'commit_cadence_minutes', None) is not None
    kernel_metadata = _task_kernel_metadata(args)
    kernel_metadata_provided = bool(kernel_metadata)
    goal = str(getattr(args, 'goal', '') or '').strip() if goal_provided else ''
    acceptance = (
        normalize_acceptance(getattr(args, 'acceptance', None)) if acceptance_provided else []
    )
    responsible_agent_id = (
        args_responsible_agent_id(args)
        if responsible_agent_id_provided
        else task_responsible_agent_id(current_task)
    )
    try:
        depends_on_task_ids = (
            normalize_task_ids(getattr(args, 'depends_on', None), strict=True)
            if depends_on_provided
            else list(current_task.get('depends_on_task_ids') or [])
        )
    except ValueError as exc:
        return fail('Invalid depends-on task id. {0}'.format(exc))
    context_refs = (
        normalize_context_refs(getattr(args, 'context_ref', None))
        if context_refs_provided
        else list(current_task.get('context_refs') or [])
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
        task_branch = (
            normalize_task_branch_value(args.task_id, getattr(args, 'task_branch', None))
            if task_branch_provided
            else str(current_task.get('task_branch') or '').strip()
        )
    except ValueError as exc:
        return fail(str(exc))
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
        or task_branch_provided
        or goal_provided
        or acceptance_provided
        or risk_budget_provided
        or responsible_agent_id_provided
        or depends_on_provided
        or context_refs_provided
        or shared_files_provided
        or shared_file_owner_task_id_provided
        or commit_cadence_minutes_provided
        or files_changed
        or args.priority is not None
        or commit_type_provided
        or kernel_metadata_provided
    ):
        return fail(
            'No updates provided. Use --title, --scope, --task-branch, --goal, --acceptance, '
            '--risk-budget, --responsible-agent-id, --depends-on, --context-ref, --type, '
            '--files, --shared-files, --shared-file-owner-task-id, or '
            '--commit-cadence-minutes.'
        )
    if goal_provided and not goal:
        return fail('Goal cannot be empty when --goal is provided.')
    if acceptance_provided and not acceptance:
        return fail('Acceptance cannot be empty when --acceptance is provided.')
    if risk_budget_provided and not risk_budget:
        return fail('Risk budget cannot be empty when --risk-budget is provided.')
    if task_branch_provided and not task_branch:
        return fail('Task branch cannot be empty when --task-branch is provided.')
    if responsible_agent_id_provided and not responsible_agent_id:
        return fail(
            'Responsible agent id cannot be empty when --responsible-agent-id or deprecated --owner is provided.'
        )
    if (
        depends_on_provided
        and getattr(args, 'depends_on', None) is not None
        and not depends_on_task_ids
    ):
        return fail('Depends-on list cannot be empty when --depends-on is provided.')
    dependency_error = dependency_reference_error(
        task_id=args.task_id,
        depends_on_task_ids=depends_on_task_ids,
        tasks=current_tasks,
    )
    if dependency_error:
        return fail(dependency_error)
    if (
        context_refs_provided
        and getattr(args, 'context_ref', None) is not None
        and not context_refs
    ):
        return fail('Context-ref list cannot be empty when --context-ref is provided.')
    if shared_files_provided and not shared_files:
        return fail('Shared files cannot be empty when --shared-files is provided.')
    if shared_file_owner_task_id_provided and not shared_file_owner_task_id:
        return fail(
            'Shared-file owner task id cannot be empty when --shared-file-owner-task-id is provided.'
        )
    combined_files = files if files_changed else list(current_task.get('files') or [])
    coordination_error = shared_coordination_error(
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
    if task_branch_provided:
        event['task_branch'] = task_branch
    if goal_provided:
        event['goal'] = goal
    if acceptance_provided:
        event['acceptance'] = acceptance
    if risk_budget_provided:
        event['risk_budget'] = risk_budget
    if responsible_agent_id_provided:
        event['responsible_agent_id'] = responsible_agent_id
    if depends_on_provided:
        event['depends_on_task_ids'] = depends_on_task_ids
    if context_refs_provided:
        event['context_refs'] = context_refs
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
    event.update(kernel_metadata)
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
    reason = str(getattr(args, 'reason', '') or '').strip()
    status_reason_error = _blocked_status_reason_error(status=args.status, reason=reason)
    if status_reason_error:
        return fail(status_reason_error)
    event = {
        'type': 'task.move',
        'agent': agent_id,
        'task_id': args.task_id,
        'status': args.status,
    }
    if reason:
        event['reason'] = reason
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


def _task_kernel_metadata(args: SimpleNamespace) -> dict:
    """Collect optional kernel-compaction task metadata from args."""
    return normalize_task_kernel_metadata_patch(args)


def run_sync(_args: SimpleNamespace) -> int:
    """Regenerate the control-plane board view.

    Args:
        _args (SimpleNamespace): Parsed CLI arguments (unused).

    Returns:
        int: Exit code.
    """
    sync_board()
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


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
        sections.append(section_payload('Summary', rows=rows))
    if bullets:
        sections.append(section_payload('Tasks', bullets=bullets))
    emit_report(
        render_report_payload(title, sections),
        report_type='agent_tasks',
        report_title=title,
        report_sections=sections,
    )


def _blocked_status_reason_error(*, status: str, reason: str) -> str:
    """Require one explicit reason when a task enters blocked status.

    Args:
        status (str): Candidate task status token.
        reason (str): Candidate blocked reason text.

    Returns:
        str: Validation error message, or an empty string when valid.
    """
    normalized_status = str(status or '').strip().lower()
    if normalized_status != 'blocked':
        return ''
    if str(reason or '').strip():
        return ''
    return 'Blocked status requires --reason.'
