"""Control-plane claim commands.

Responsibility: Handle claim lifecycle commands and record claim events.
Usage: Called by CLI entrypoints with parsed arguments.
Boundary: Assumes control-plane layout exists and only touches claim state.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.agents.commands.claim_guardrails import claim_binding_error
from di_effect_cli.agents.commands.claim_guardrails import claim_convergence_error
from di_effect_cli.agents.commands.claim_guardrails import claim_coordination_error
from di_effect_cli.agents.commands.claim_guardrails import claim_dependency_error
from di_effect_cli.agents.commands.claim_guardrails import claim_takeover_error
from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.constants import DEFAULT_CLAIM_TTL_MIN
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import normalize_context_refs
from di_effect_cli.agents.core.identity import normalize_task_ids
from di_effect_cli.agents.core.identity import validate_task_id
from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.git.status import git_status_files
from di_effect_cli.agents.io.json import read_json
from di_effect_cli.agents.io.json import write_json
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.claims import touch_claim_file
from di_effect_cli.agents.state.events import append_event
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.executions import bind_task_execution
from di_effect_cli.agents.state.executions import release_task_execution
from di_effect_cli.agents.state.tasks import build_state
from di_effect_cli.agents.state.tasks import task_exists
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.task_worktree import ensure_task_worktree
from di_effect_tooling.repo.worktree_runtime import describe_task_worktree_binding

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
# Types and Constants
# ============================================================================

_CLAIM_WORKTREE_BOOTSTRAP_ENV = 'DI_EFFECT_AGENT_WORKTREE_BOOTSTRAP_ACTIVE'

# ============================================================================
# Public API
# ============================================================================


def claim_task(task_id: str, agent_id: str, ttl_minutes: int, force: bool = False) -> int:
    """Create or take over a claim for a task.

    Args:
        task_id (str): Task identifier to claim.
        agent_id (str): Agent identifier for the claim.
        ttl_minutes (int): Time-to-live in minutes.
        force (bool): Whether to force takeover of stale claims.

    Returns:
        int: Status code (0 on success).
    """
    ensure_layout()
    claim_path = get_paths().claims_dir / '{0}.lock'.format(task_id)
    claim_error = claim_takeover_error(claim_path=claim_path, force=force)
    if claim_error:
        return fail(claim_error)
    tasks, _ = build_state(load_events())
    task = tasks.get(task_id) or {}
    dependency_error = claim_dependency_error(task, tasks)
    if dependency_error:
        return fail(dependency_error)
    claims = load_claims()
    try:
        binding = describe_task_worktree_binding(
            get_paths().root,
            branch_name=str(task.get('task_branch') or task_id).strip() or task_id,
            current_root=get_paths().root,
        )
    except RuntimeError as exc:
        return fail(str(exc))
    binding_error = claim_binding_error(task_id, binding)
    if binding_error:
        return fail(binding_error)
    coordination_error = claim_coordination_error(
        task_id=task_id,
        tasks=tasks,
        claims=claims,
        binding=binding,
    )
    if coordination_error:
        return fail(coordination_error)
    execution = bind_task_execution(
        task_id,
        agent_id=agent_id,
        disposition='active',
        task_branch=binding.task_branch,
        checkout_root=binding.current_root.as_posix(),
        checkout_branch=binding.current_branch,
        checkout_kind=binding.current_checkout_kind,
        primary_root=binding.primary_root.as_posix(),
        primary_expected_branch=binding.primary_expected_branch,
        expected_checkout_root=binding.expected_task_worktree_path.as_posix(),
        explicit_execution_id=str((claims.get(task_id) or {}).get('execution_id') or '').strip(),
    )
    claim = {
        'task_id': task_id,
        'agent': agent_id,
        'created': now_ts(),
        'touched': now_ts(),
        'ttl_minutes': ttl_minutes,
        'task_branch': binding.task_branch,
        'checkout_root': binding.current_root.as_posix(),
        'checkout_branch': binding.current_branch,
        'checkout_kind': binding.current_checkout_kind,
        'primary_root': binding.primary_root.as_posix(),
        'primary_expected_branch': binding.primary_expected_branch,
        'primary_matches_expected': binding.primary_matches_expected,
        'expected_checkout_root': binding.expected_task_worktree_path.as_posix(),
        'execution_id': execution['execution_id'],
        'execution_disposition': execution['disposition'],
        'worktree_root': binding.current_root.as_posix(),
        'branch': binding.current_branch,
        'checkout_role': binding.current_checkout_kind,
        'expected_primary_branch': binding.primary_expected_branch,
    }
    try:
        write_json(claim_path, claim, indent=2, mode='x')
    except FileExistsError:
        return fail('Task already claimed.')
    convergence_error = claim_convergence_error(
        task_id=task_id,
        claim_path=claim_path,
        checkout_root=binding.current_root.as_posix(),
        execution_id=str(execution.get('execution_id') or '').strip(),
    )
    if convergence_error:
        return fail(convergence_error)
    append_event(
        {
            'type': 'claim',
            'agent': agent_id,
            'task_id': task_id,
            'ttl_minutes': ttl_minutes,
            'task_branch': binding.task_branch,
            'checkout_root': binding.current_root.as_posix(),
            'checkout_branch': binding.current_branch,
            'checkout_kind': binding.current_checkout_kind,
            'primary_root': binding.primary_root.as_posix(),
            'primary_expected_branch': binding.primary_expected_branch,
            'primary_matches_expected': binding.primary_matches_expected,
            'expected_checkout_root': binding.expected_task_worktree_path.as_posix(),
            'execution_id': execution['execution_id'],
            'execution_disposition': execution['disposition'],
            'transition_capsule': execution.get('transition_capsule') or {},
            'worktree_root': binding.current_root.as_posix(),
            'branch': binding.current_branch,
            'checkout_role': binding.current_checkout_kind,
            'expected_primary_branch': binding.primary_expected_branch,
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
    claim = read_json(claim_path) or {}
    execution = release_task_execution(
        task_id,
        agent_id=agent_id,
        status=status,
        explicit_execution_id=str(claim.get('execution_id') or '').strip(),
    )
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
    if execution is not None:
        event['execution_id'] = execution['execution_id']
        event['execution_disposition'] = execution['disposition']
        event['transition_capsule'] = execution.get('transition_capsule') or {}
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
    tasks, _ = build_state(load_events())
    if args.task_id not in tasks and not task_exists(args.task_id):
        return fail('Task not found. Use task add first.')
    bootstrap_exit = _maybe_bootstrap_claim(
        args=args, agent_id=agent_id, task=tasks.get(args.task_id)
    )
    if bootstrap_exit is not None:
        return bootstrap_exit
    result = claim_task(args.task_id, agent_id, args.ttl_minutes, force=args.force)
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
    task_id = str(getattr(args, 'task_id', '') or '').strip()
    if task_id:
        error = validate_task_id(task_id)
        if error:
            return fail(error)
    try:
        related_task_ids = normalize_task_ids(getattr(args, 'related_task', None), strict=True)
    except ValueError as exc:
        return fail('Invalid related-task id. {0}'.format(exc))
    refs = normalize_context_refs(getattr(args, 'ref', None))
    kind = str(getattr(args, 'kind', 'note') or 'note').strip().lower() or 'note'
    event = {
        'type': 'note',
        'agent': agent_id,
        'message': args.message,
        'kind': kind,
    }
    if task_id:
        event['task_id'] = task_id
    if related_task_ids:
        event['related_task_ids'] = related_task_ids
    if refs:
        event['refs'] = refs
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


def _maybe_bootstrap_claim(
    *,
    args: SimpleNamespace,
    agent_id: str,
    task: Optional[Dict],
) -> Optional[int]:
    """Bootstrap and re-run claim from the canonical task worktree when needed."""
    if os.environ.get(_CLAIM_WORKTREE_BOOTSTRAP_ENV) == '1':
        return None
    if not bool(getattr(args, 'bootstrap_worktree', True)):
        return None
    task_id = str(getattr(args, 'task_id', '') or '').strip()
    task_branch_token = str((task or {}).get('task_branch') or task_id).strip() or task_id
    try:
        binding = describe_task_worktree_binding(
            get_paths().root,
            branch_name=task_branch_token,
            current_root=get_paths().root,
        )
    except RuntimeError as exc:
        return fail(str(exc))
    if str(getattr(binding, 'current_checkout_kind', '') or '').strip() != 'primary':
        return None
    try:
        bootstrap = ensure_task_worktree(
            get_paths().root,
            branch_name=binding.task_branch,
            current_root=get_paths().root,
        )
    except (RuntimeError, ValueError) as exc:
        return fail(str(exc))
    env = dict(os.environ)
    env[_CLAIM_WORKTREE_BOOTSTRAP_ENV] = '1'
    env['AGENT_ID'] = agent_id
    command = [
        sys.executable,
        '-m',
        'di_effect_cli.agents.cli',
        'claim',
        task_id,
        '--ttl-min',
        str(int(getattr(args, 'ttl_minutes', DEFAULT_CLAIM_TTL_MIN) or DEFAULT_CLAIM_TTL_MIN)),
    ]
    if bool(getattr(args, 'force', False)):
        command.append('--force')
    if bool(getattr(args, 'sync_files', False)):
        command.append('--sync-files')
    result = run_command(
        command,
        cwd=bootstrap.worktree_path,
        env=env,
        capture_output=True,
        encoding='utf-8',
    )
    if result.returncode == 0:
        return 0
    detail = str(result.stderr or result.stdout or '').strip()
    message = 'Failed to claim {0} from task worktree {1}: {2}'.format(
        task_id,
        bootstrap.worktree_path.as_posix(),
        detail or 'unknown error',
    )
    return fail(message)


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
        sections.append(section_payload('Summary', rows=rows))
    if body:
        sections.append(section_payload('Details', body=body))
    emit_report(
        render_report_payload(title, sections),
        report_type='agent_claim',
        report_title=title,
        report_sections=sections,
    )
