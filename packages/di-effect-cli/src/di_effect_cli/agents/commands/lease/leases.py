"""Control-plane lease commands.

Responsibility: Handle lease acquisition and release lifecycle commands against lease state.
Usage: Called by CLI entrypoints with parsed arguments.
Boundary: Assumes control-plane layout exists and only touches lease state.
"""

# ============================================================================
# Imports
# ============================================================================

import sys  # noqa: F401
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.agents.commands.lease._coordination_support import (
    _blocking_coordination_action_preview,  # noqa: F401
)
from di_effect_cli.agents.commands.lease._lease_acquire_runtime import _run_lease_acquire
from di_effect_cli.agents.commands.lease._notes import _run_note
from di_effect_cli.agents.commands.lease._notes import _run_touch
from di_effect_cli.agents.commands.lease._runtime_facade import (  # noqa: F401
    _blocking_coordination_actions,
)
from di_effect_cli.agents.commands.lease._runtime_facade import _claim_coordination_actions_for_task
from di_effect_cli.agents.commands.lease._runtime_facade import _converge_task_to_active_directive
from di_effect_cli.agents.commands.lease._runtime_facade import _finalize_lease_mutation
from di_effect_cli.agents.commands.lease._runtime_facade import _lease_acquire_precondition_error
from di_effect_cli.agents.commands.lease._runtime_facade import _lease_coordination_priority_error
from di_effect_cli.agents.commands.lease._runtime_facade import _lease_force_override_reasons
from di_effect_cli.agents.commands.lease._runtime_facade import _lease_support_deps
from di_effect_cli.agents.commands.lease._runtime_facade import _maybe_bootstrap_lease_acquire
from di_effect_cli.agents.commands.lease._runtime_facade import _shared_paths_or_exit
from di_effect_cli.agents.commands.lease.guardrails import lease_binding_error
from di_effect_cli.agents.commands.lease.guardrails import lease_convergence_error
from di_effect_cli.agents.commands.lease.guardrails import lease_coordination_error
from di_effect_cli.agents.commands.lease.guardrails import lease_takeover_error
from di_effect_cli.agents.commands.lease.reporting import emit_coordination_action_report
from di_effect_cli.agents.commands.operations.observation import resolve_agent_observation_gate
from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import validate_task_id
from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.core.validation import force_note_option
from di_effect_cli.agents.core.worktree import binding_checkout_metadata
from di_effect_cli.agents.core.worktree import checkout_single_writer_error
from di_effect_cli.agents.git.status import git_status_files
from di_effect_cli.agents.io.json import read_json
from di_effect_cli.agents.io.json import write_json
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.analysis.control_plane_snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.agents.state.runtime.coordination import claim_coordination_actions  # noqa: F401
from di_effect_cli.agents.state.runtime.directives import sync_active_directive
from di_effect_cli.agents.state.runtime.observation import ack_agent_observation
from di_effect_cli.agents.state.runtime.observation import project_agent_awareness
from di_effect_cli.agents.state.runtime.observation import refresh_agent_presence
from di_effect_cli.agents.state.storage.events import append_event
from di_effect_cli.agents.state.storage.leases import touch_lease_file  # noqa: F401
from di_effect_cli.agents.state.storage.tasks import task_exists
from di_effect_cli.agents.state.views.board import sync_control_plane_views
from di_effect_contracts.repo.events.lease import LEASE_ACQUIRE_EVENT_TYPE
from di_effect_contracts.repo.events.lease import LEASE_RELEASE_EVENT_TYPE
from di_effect_tooling.process.commands.execution.run import run_command  # noqa: F401
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath  # noqa: F401
from di_effect_tooling.repo.task_execution.binding import TaskExecutionBinding
from di_effect_tooling.repo.task_execution.binding import (
    task_execution_binding_from_checkout_metadata,
)
from di_effect_tooling.repo.task_execution.transitions import record_task_execution_state
from di_effect_tooling.repo.task_worktree.bootstrap.control import (
    ensure_task_worktree,  # noqa: F401
)
from di_effect_tooling.repo.task_worktree.branches.identity import describe_task_worktree_binding

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'acquire_task_lease',
    'release_task_lease',
    'run_lease_acquire',
    'run_lease_release',
    'run_note',
    'run_touch',
]

# ============================================================================
# Public API
# ============================================================================


def acquire_task_lease(  # noqa: C901, PLR0911
    task_id: str,
    agent_id: str,
    ttl_minutes: int,
    force: bool = False,
    paths: Optional[object] = None,
    force_override_reasons: Optional[List[str]] = None,
    force_note: str = '',
) -> int:
    """Acquire or take over a task lease.

    Args:
        task_id (str): Task identifier to lease.
        agent_id (str): Agent identifier acquiring the lease.
        ttl_minutes (int): Time-to-live in minutes.
        force (bool): Whether to force takeover of stale leases.
        paths (Optional[object]): Optional resolved control-plane paths namespace.
        force_override_reasons (Optional[List[str]]): Optional structured reasons for break-glass acquisition.
        force_note (str): Optional operator note explaining one break-glass acquisition.

    Returns:
        int: Status code (0 on success).

    Raises:
        RuntimeError: If execution binding unexpectedly returns no record.
    """
    paths = get_paths() if paths is None else paths
    session_error = checkout_single_writer_error(paths.root)
    if session_error:
        return fail(session_error)
    ensure_layout(paths=paths)
    lease_path = paths.leases_dir / '{0}.lock'.format(task_id)
    takeover_error = lease_takeover_error(lease_path=lease_path, force=force)
    if takeover_error:
        return fail(takeover_error)
    directive = sync_active_directive(paths=paths)
    snapshot = resolve_control_plane_snapshot(paths=paths)
    tasks = snapshot.tasks
    task = dict(tasks.get(task_id) or {})
    task = _converge_task_to_active_directive(
        task_id=task_id,
        task=task,
        agent_id=agent_id,
        directive=directive,
        paths=paths,
    )
    tasks[task_id] = task
    priority_error = _lease_coordination_priority_error(
        task_id=task_id,
        agent_id=agent_id,
        snapshot=snapshot,
        force=force,
    )
    if priority_error:
        return fail(priority_error)
    precondition_error = _lease_acquire_precondition_error(
        task_id=task_id,
        task=task,
        tasks=tasks,
        directive=directive,
    )
    if precondition_error:
        return fail(precondition_error)
    normalized_force_note = _normalized_force_note(force_note)
    force_note_error = _lease_force_note_error(force=force, force_note=normalized_force_note)
    if force_note_error:
        return fail(force_note_error)
    normalized_force_override_reasons = _merge_unique_tokens(force_override_reasons or [])
    if force and not normalized_force_override_reasons:
        normalized_force_override_reasons = _merge_unique_tokens(
            _lease_force_override_reasons(
                task_id=task_id,
                agent_id=agent_id,
                snapshot=snapshot,
            )
        )
    if force and not normalized_force_override_reasons:
        normalized_force_override_reasons = ['explicit-force']
    leases = snapshot.leases
    try:
        binding = describe_task_worktree_binding(
            paths.root,
            branch_name=str(task.get('task_branch') or task_id).strip() or task_id,
            current_root=paths.root,
        )
    except RuntimeError as exc:
        return fail(str(exc))
    binding_error = lease_binding_error(task_id, binding)
    if binding_error:
        return fail(binding_error)
    coordination_error = lease_coordination_error(
        task_id=task_id,
        task=task,
        tasks=tasks,
        leases=leases,
        task_executions=snapshot.task_executions,
        binding=binding,
        force=force,
    )
    if coordination_error:
        return fail(coordination_error)
    checkout_metadata = binding_checkout_metadata(binding)
    execution_binding = task_execution_binding_from_checkout_metadata(
        task_branch=binding.task_branch,
        agent_id=agent_id,
        checkout_metadata=checkout_metadata,
    )
    execution_store = paths.execution_store
    execution = record_task_execution_state(
        task_id,
        disposition='active',
        binding=execution_binding,
        explicit_execution_id=str((leases.get(task_id) or {}).get('execution_id') or '').strip(),
        transitions=task.get('transitions'),
        store=execution_store,
    )
    if execution is None:
        raise RuntimeError('Execution binding unexpectedly returned no record.')
    lease = {
        'task_id': task_id,
        'agent': agent_id,
        'created': now_ts(),
        'touched': now_ts(),
        'ttl_minutes': ttl_minutes,
        'task_branch': binding.task_branch,
        **checkout_metadata,
        'execution_id': execution['execution_id'],
        'execution_disposition': execution['disposition'],
    }
    if force:
        lease['forced'] = True
        lease['force_override_reasons'] = normalized_force_override_reasons
        lease['force_note'] = normalized_force_note
    try:
        write_json(lease_path, lease, indent=2, mode='x')
    except FileExistsError:
        return fail('Task already leased.')
    convergence_error = lease_convergence_error(
        task_id=task_id,
        lease_path=lease_path,
        execution_store=execution_store,
        checkout_root=binding.current_root.as_posix(),
        execution_id=str(execution.get('execution_id') or '').strip(),
    )
    if convergence_error:
        return fail(convergence_error)
    event = {
        'type': LEASE_ACQUIRE_EVENT_TYPE,
        'agent': agent_id,
        'task_id': task_id,
        'ttl_minutes': ttl_minutes,
        'task_branch': binding.task_branch,
        **checkout_metadata,
        'execution_id': execution['execution_id'],
        'execution_disposition': execution['disposition'],
        'transition_capsule': execution.get('transition_capsule') or {},
    }
    if force:
        event['forced'] = True
        event['force_override_reasons'] = normalized_force_override_reasons
        event['force_note'] = normalized_force_note
    append_event(event, paths=paths)
    snapshot.leases[task_id] = {**lease, 'stale': False}
    snapshot.events.append(event)
    _finalize_lease_mutation(
        agent_id=agent_id,
        paths=paths,
        coordination_task_ids=[task_id],
    )
    return 0


def release_task_lease(
    task_id: str,
    agent_id: str,
    status: str,
    paths: Optional[object] = None,
) -> int:
    """Release a task lease and emit a lease-release event.

    Args:
        task_id (str): Task identifier to release.
        agent_id (str): Agent identifier releasing the lease.
        status (str): Release status to record.
        paths (Optional[object]): Optional resolved control-plane paths namespace.

    Returns:
        int: Status code (0 on success).
    """
    paths = get_paths() if paths is None else paths
    session_error = checkout_single_writer_error(paths.root)
    if session_error:
        return fail(session_error)
    snapshot = resolve_control_plane_snapshot(paths=paths)
    lease_path = paths.leases_dir / '{0}.lock'.format(task_id)
    if not lease_path.exists():
        return fail('Lease not found.')
    lease = read_json(lease_path) or {}
    execution = record_task_execution_state(
        task_id,
        disposition=('sealed' if str(status or '').strip() == 'done' else 'handoff'),
        binding=TaskExecutionBinding(agent_id=agent_id),
        explicit_execution_id=str(lease.get('execution_id') or '').strip(),
        create_missing=False,
        store=paths.execution_store,
    )
    try:
        lease_path.unlink()
    except OSError:
        return fail('Failed to release lease.')
    event = {
        'type': LEASE_RELEASE_EVENT_TYPE,
        'agent': agent_id,
        'task_id': task_id,
        'status': status,
    }
    if execution is not None:
        event['execution_id'] = execution['execution_id']
        event['execution_disposition'] = execution['disposition']
        event['transition_capsule'] = execution.get('transition_capsule') or {}
    append_event(event, paths=paths)
    snapshot.leases.pop(task_id, None)
    snapshot.events.append(event)
    _finalize_lease_mutation(
        agent_id=agent_id,
        paths=paths,
        coordination_task_ids=[task_id],
    )
    return 0


def run_lease_acquire(args: SimpleNamespace) -> int:
    """Handle the CLI lease-acquire command.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    return _run_lease_acquire(args, deps=_lease_acquire_deps())


def run_lease_release(args: SimpleNamespace) -> int:
    """Handle the CLI lease-release command.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    paths, exit_code = _shared_paths_or_exit()
    if exit_code is not None:
        return exit_code
    error = validate_task_id(args.task_id)
    if error:
        return fail(error)
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    snapshot = resolve_control_plane_snapshot(paths=paths)
    observation_gate = resolve_agent_observation_gate(
        snapshot,
        str(agent_id or '').strip(),
        action_label='lease release for task {0}'.format(args.task_id),
        coordination_task_ids=[args.task_id],
        force=False,
        force_available=False,
        require_current_heartbeat=True,
        project_awareness_fn=project_agent_awareness,
    )
    if observation_gate['error']:
        return fail(str(observation_gate['error']))
    result = release_task_lease(args.task_id, agent_id, args.status, paths=paths)
    if result != 0 or bool(getattr(args, 'quiet', False)):
        return result
    snapshot = resolve_control_plane_snapshot(paths=paths)
    emit_coordination_action_report(
        'Lease Released',
        rows=[
            ('Task', args.task_id),
            ('Agent', agent_id),
            ('Status', args.status),
        ],
        snapshot=snapshot,
        agent_id=agent_id,
        task_id=args.task_id,
        coordination_task_ids=[args.task_id],
    )
    return result


def run_note(args: SimpleNamespace) -> int:
    """Handle the CLI note command."""
    return _run_note(args, deps=_lease_support_deps())


def run_touch(args: SimpleNamespace) -> int:
    """Handle the CLI touch command."""
    return _run_touch(args, deps=_lease_support_deps())


# ============================================================================
# Private Helpers
# ============================================================================


def _lease_acquire_deps() -> object:
    """Return the injected dependency surface for the lease-acquire runtime."""
    return SimpleNamespace(
        acquire_task_lease=acquire_task_lease,
        ack_agent_observation=ack_agent_observation,
        agent_id_required_message=AGENT_ID_REQUIRED_MESSAGE,
        append_event=append_event,
        claim_coordination_actions_for_task=_claim_coordination_actions_for_task,
        emit_coordination_action_report=emit_coordination_action_report,
        fail=fail,
        force_note_option=force_note_option,
        get_agent_id=get_agent_id,
        git_status_files=git_status_files,
        lease_force_note_error=_lease_force_note_error,
        lease_force_override_reasons=_lease_force_override_reasons,
        maybe_bootstrap_lease_acquire=_maybe_bootstrap_lease_acquire,
        merge_unique_tokens=_merge_unique_tokens,
        normalized_force_note=_normalized_force_note,
        project_agent_awareness=project_agent_awareness,
        refresh_agent_presence=refresh_agent_presence,
        resolve_agent_observation_gate=resolve_agent_observation_gate,
        resolve_control_plane_snapshot=resolve_control_plane_snapshot,
        shared_paths_or_exit=_shared_paths_or_exit,
        sync_control_plane_views=sync_control_plane_views,
        task_exists=task_exists,
        validate_task_id=validate_task_id,
    )


def _merge_unique_tokens(*values: object) -> List[str]:
    """Return unique non-empty string tokens while preserving order."""
    tokens: List[str] = []
    seen = set()
    for value in values:
        if not isinstance(value, list):
            continue
        for item in value:
            token = str(item or '').strip()
            if not token or token in seen:
                continue
            tokens.append(token)
            seen.add(token)
    return tokens


def _normalized_force_note(value: object) -> str:
    """Return one normalized force note string."""
    return force_note_option(str(value or ''))


def _lease_force_note_error(*, force: bool, force_note: str) -> str:
    """Return one validation error for the force-note contract."""
    if force and not force_note:
        return (
            'Force override requires --force-note explaining why this break-glass takeover '
            'is necessary now.'
        )
    if force_note and not force:
        return '--force-note requires --force.'
    return ''
