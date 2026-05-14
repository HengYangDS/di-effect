"""Control-plane lease commands.

Responsibility: Handle lease acquisition and release lifecycle commands against lease state.
Usage: Called by CLI entrypoints with parsed arguments.
Boundary: Assumes control-plane layout exists and only touches lease state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

import di_effect_cli.control_plane.commands.lease._runtime.boundary as lease_runtime
from di_effect_cli.control_plane.commands.lease.guardrails import lease_binding_error
from di_effect_cli.control_plane.commands.lease.guardrails import lease_convergence_error
from di_effect_cli.control_plane.commands.lease.guardrails import lease_coordination_error
from di_effect_cli.control_plane.commands.lease.guardrails import lease_dependency_error
from di_effect_cli.control_plane.commands.lease.guardrails import lease_start_contract_error
from di_effect_cli.control_plane.commands.lease.guardrails import lease_takeover_error
from di_effect_cli.control_plane.commands.lease.guardrails import lease_takeover_evidence
from di_effect_cli.control_plane.commands.lease.reporting import emit_coordination_action_report
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_awareness,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_mutation_error,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_mutation_gate,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_observation_gate_awareness,
)
from di_effect_cli.control_plane.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.control_plane.core.constants import DEFAULT_LEASE_TTL_MIN
from di_effect_cli.control_plane.core.identity import get_agent_id
from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.core.identity import normalize_task_ids
from di_effect_cli.control_plane.core.identity import validate_task_id
from di_effect_cli.control_plane.core.time import now_ts
from di_effect_cli.control_plane.core.validation import force_note_option
from di_effect_cli.control_plane.core.worktree import binding_checkout_metadata
from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_cli.control_plane.git.status import git_status_files
from di_effect_cli.control_plane.io.json import read_json
from di_effect_cli.control_plane.io.json import write_json
from di_effect_cli.control_plane.io.output import fail
from di_effect_cli.control_plane.io.paths import ensure_layout
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.state.analysis.awareness.model import (
    coordination_action_is_actionable_for_agent,
)
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.analysis.execution.continuity import (
    resolve_task_continuity_snapshot,
)
from di_effect_cli.control_plane.state.analysis.task.convergence import (
    resolve_task_convergence_profile_sources,
)
from di_effect_cli.control_plane.state.runtime.coordination import claim_coordination_actions
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_blocking_claim_owner,
)
from di_effect_cli.control_plane.state.runtime.coordination_claims import coordination_action_key
from di_effect_cli.control_plane.state.runtime.directives import sync_active_directive
from di_effect_cli.control_plane.state.runtime.observation import ack_agent_observation
from di_effect_cli.control_plane.state.runtime.observation import project_agent_awareness
from di_effect_cli.control_plane.state.runtime.observation import refresh_agent_presence
from di_effect_cli.control_plane.state.storage.events import append_event
from di_effect_cli.control_plane.state.storage.leases import touch_lease_file
from di_effect_cli.control_plane.state.storage.tasks import task_exists
from di_effect_cli.control_plane.state.views.board import sync_control_plane_views
from di_effect_contracts.repo.events.lease import LEASE_ACQUIRE_EVENT_TYPE
from di_effect_contracts.repo.events.lease import LEASE_RELEASE_EVENT_TYPE
from di_effect_core.normalize.tokens.sequences.lists import merge_list_tokens
from di_effect_core.normalize.tokens.text import first_text_token
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.normalize.tokens.text import text_token_is
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.repo.control_plane.directives import build_task_directive_kernel_patch
from di_effect_tooling.repo.control_plane.directives import evaluate_task_directive_alignment
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.task_execution.binding import TaskExecutionBinding
from di_effect_tooling.repo.task_execution.binding import (
    task_execution_binding_from_checkout_metadata,
)
from di_effect_tooling.repo.task_execution.transitions import record_task_execution_state
from di_effect_tooling.repo.task_worktree.bootstrap.control import ensure_task_worktree
from di_effect_tooling.repo.task_worktree.branches.identity import describe_task_worktree_binding

# ============================================================================
# Types and Constants
# ============================================================================

COORDINATION_ACTION_PREVIEW_LIMIT = 2
LEASE_ACQUIRE_WORKTREE_BOOTSTRAP_ENV = 'DI_EFFECT_AGENT_WORKTREE_BOOTSTRAP_ACTIVE'
_LEASE_DEPENDENCY_PATCH_SURFACE = (
    DEFAULT_LEASE_TTL_MIN,
    apply_pythonpath,
    build_task_directive_kernel_patch,
    claim_coordination_actions,
    command_detail,
    command_ok,
    coordination_action_blocking_claim_owner,
    coordination_action_is_actionable_for_agent,
    coordination_action_key,
    ensure_task_worktree,
    evaluate_task_directive_alignment,
    lease_dependency_error,
    lease_start_contract_error,
    normalize_context_refs,
    normalize_task_ids,
    run_command,
    touch_lease_file,
)

# ============================================================================
# Public API
# ============================================================================


def acquire_task_lease(  # noqa: C901, PLR0911, PLR0912, PLR0915
    task_id: str,
    agent_id: str,
    ttl_minutes: int,
    force: bool = False,
    paths: Optional[RuntimeNamespace] = None,
    force_override_reasons: Optional[List[str]] = None,
    force_note: str = '',
) -> int:
    """Acquire or take over a task lease."""
    paths = get_paths() if paths is None else paths
    support_deps = lease_runtime.lease_support_dependencies()
    session_error = checkout_single_writer_error(paths.root, current_agent_id=agent_id)
    if session_error:
        return fail(session_error)
    ensure_layout(paths=paths)
    lease_path = paths.leases_dir / f'{task_id}.lock'
    takeover_error = lease_takeover_error(lease_path=lease_path, force=force)
    if takeover_error:
        return fail(takeover_error)
    normalized_force_note = _normalized_force_note(force_note)
    force_note_error = _lease_force_note_error(force=force, force_note=normalized_force_note)
    if force_note_error:
        return fail(force_note_error)
    takeover_evidence = lease_takeover_evidence(lease_path=lease_path, force=force)
    directive = sync_active_directive(paths=paths, current_agent_id=agent_id)
    snapshot = resolve_control_plane_snapshot(paths=paths)
    tasks = snapshot.tasks
    task = dict(tasks.get(task_id) or {})
    task = lease_runtime.acquisition_directives.converge_task_to_active_directive(
        task_id=task_id,
        task=task,
        agent_id=agent_id,
        directive=directive,
        paths=paths,
        deps=support_deps,
    )
    tasks[task_id] = task
    priority_error = lease_runtime.coordination_actions.lease_coordination_priority_error(
        task_id=task_id,
        agent_id=agent_id,
        snapshot=snapshot,
        force=force,
        deps=support_deps,
    )
    if priority_error:
        return fail(priority_error)
    current_task_lease = None
    if not takeover_evidence and isinstance(snapshot.leases, dict):
        current_task_lease = snapshot.leases.get(task_id)
    task_convergence_profile = resolve_task_convergence_profile_sources(
        task,
        task_id=task_id,
        tasks=tasks,
        lease=current_task_lease,
        leases=snapshot.leases if isinstance(snapshot.leases, dict) else {},
        execution=snapshot.task_executions.get(task_id)
        if isinstance(snapshot.task_executions, dict)
        else None,
        task_executions=snapshot.task_executions
        if isinstance(snapshot.task_executions, dict)
        else {},
        root=paths.root,
        handoffs_dir=paths.handoffs_dir,
        agent_id=agent_id,
    )
    precondition_error = lease_runtime.acquisition_preconditions.lease_acquire_precondition_error(
        task_id=task_id,
        task=task,
        tasks=tasks,
        directive=directive,
        execution=snapshot.task_executions.get(task_id)
        if isinstance(snapshot.task_executions, dict)
        else None,
        root=paths.root,
        handoffs_dir=paths.handoffs_dir,
        task_convergence_profile=task_convergence_profile,
        deps=support_deps,
    )
    if precondition_error:
        return fail(precondition_error)
    normalized_force_override_reasons = merge_list_tokens(force_override_reasons or [])
    if force and not normalized_force_override_reasons:
        normalized_force_override_reasons = merge_list_tokens(
            lease_runtime.coordination_actions.lease_force_override_reasons(
                task_id=task_id,
                agent_id=agent_id,
                snapshot=snapshot,
                awareness=None,
                deps=support_deps,
            )
        )
    if force and not normalized_force_override_reasons:
        normalized_force_override_reasons = ['explicit-force']
    leases = dict(snapshot.leases)
    if takeover_evidence:
        leases.pop(task_id, None)
    try:
        binding = describe_task_worktree_binding(
            paths.root,
            branch_name=first_text_token(task.get('task_branch'), task_id) or task_id,
            current_root=paths.root,
        )
    except RuntimeError as exc:
        return fail(str(exc))
    binding_error = lease_binding_error(task_id, binding, agent_id=agent_id)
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
        root=paths.root,
        handoffs_dir=paths.handoffs_dir,
        task_convergence_profile=task_convergence_profile,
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
        explicit_execution_id=text_token((leases.get(task_id) or {}).get('execution_id')),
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
    if takeover_evidence:
        lease['takeover'] = takeover_evidence
    try:
        if takeover_evidence:
            takeover_error = lease_takeover_error(lease_path=lease_path, force=force)
            if takeover_error:
                return fail(takeover_error)
            try:
                lease_path.unlink()
            except OSError:
                return fail('Failed to replace stale lease.')
        write_json(lease_path, lease, indent=2, mode='x')
    except FileExistsError:
        return fail('Task already leased.')
    convergence_error = lease_convergence_error(
        task_id=task_id,
        lease_path=lease_path,
        execution_store=execution_store,
        checkout_root=binding.current_root.as_posix(),
        execution_id=text_token(execution.get('execution_id')),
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
    if takeover_evidence:
        event['takeover'] = takeover_evidence
    append_event(event, paths=paths)
    snapshot.leases[task_id] = {**lease, 'stale': False}
    snapshot.events.append(event)
    lease_runtime.mutation_state.finalize_lease_mutation(
        agent_id=agent_id,
        paths=paths,
        coordination_task_ids=[task_id],
        deps=support_deps,
    )
    return 0


def release_task_lease(
    task_id: str,
    agent_id: str,
    status: str,
    paths: Optional[RuntimeNamespace] = None,
) -> int:
    """Release a task lease and emit a lease-release event."""
    paths = get_paths() if paths is None else paths
    support_deps = lease_runtime.lease_support_dependencies()
    session_error = checkout_single_writer_error(paths.root, current_agent_id=agent_id)
    if session_error:
        return fail(session_error)
    snapshot = resolve_control_plane_snapshot(paths=paths)
    lease_path = paths.leases_dir / f'{task_id}.lock'
    if not lease_path.exists():
        return fail('Lease not found.')
    lease = read_json(lease_path) or {}
    tasks = snapshot.tasks if isinstance(getattr(snapshot, 'tasks', None), dict) else {}
    task = dict(tasks.get(task_id) or {})
    task_executions = (
        snapshot.task_executions
        if isinstance(getattr(snapshot, 'task_executions', None), dict)
        else {}
    )
    current_execution = dict(task_executions.get(task_id) or {})
    continuity = resolve_task_continuity_snapshot(
        task,
        root=paths.root,
        handoffs_dir=paths.handoffs_dir,
        execution=current_execution,
    )
    continuity_capsule = (
        continuity.transition_capsule
        if isinstance(getattr(continuity, 'transition_capsule', {}), dict)
        else {}
    )
    release_binding = task_execution_binding_from_checkout_metadata(
        task_branch=first_text_token(
            continuity_capsule.get('task_branch') or current_execution.get('task_branch'),
            lease.get('task_branch'),
            task.get('task_branch'),
        ),
        agent_id=agent_id,
        checkout_metadata={
            **lease,
            **current_execution,
            **continuity_capsule,
        },
    )
    handoff_json_ref = first_text_token(
        getattr(continuity, 'handoff_json_ref', '') or current_execution.get('handoff_json_ref'),
        task.get('handoff_json_ref'),
    )
    execution = record_task_execution_state(
        task_id,
        disposition=('sealed' if text_token_is(status, 'done') else 'handoff'),
        binding=release_binding or TaskExecutionBinding(agent_id=agent_id),
        handoff_json_ref=handoff_json_ref,
        transition_capsule=continuity_capsule,
        explicit_execution_id=text_token(lease.get('execution_id')),
        create_missing=False,
        store=paths.execution_store,
    )
    try:
        lease_path.unlink()
    except OSError:
        return fail('Failed to release lease.')
    event: Dict[str, object] = {
        'type': LEASE_RELEASE_EVENT_TYPE,
        'agent': agent_id,
        'task_id': task_id,
        'status': status,
    }
    if execution is not None:
        event['execution_id'] = execution['execution_id']
        event['execution_disposition'] = execution['disposition']
        event['transition_capsule'] = execution.get('transition_capsule') or {}
        handoff_json_ref = text_token(execution.get('handoff_json_ref'))
        if handoff_json_ref:
            event['handoff_json_ref'] = handoff_json_ref
    append_event(event, paths=paths)
    snapshot.leases.pop(task_id, None)
    snapshot.events.append(event)
    lease_runtime.mutation_state.finalize_lease_mutation(
        agent_id=agent_id,
        paths=paths,
        coordination_task_ids=[task_id],
        deps=support_deps,
    )
    return 0


def run_lease_acquire(args: RuntimeNamespace) -> int:
    """Handle the CLI lease-acquire command."""
    return lease_runtime.acquisition_command.run_lease_acquire(
        args,
        deps=_lease_acquire_deps(),
    )


def run_lease_release(args: RuntimeNamespace) -> int:
    """Handle the CLI lease-release command."""
    paths, exit_code = lease_runtime.mutation_state.shared_paths_or_exit(
        deps=lease_runtime.lease_support_dependencies()
    )
    if exit_code is not None:
        return exit_code
    error = validate_task_id(args.task_id)
    if error:
        return fail(error)
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    snapshot = resolve_control_plane_snapshot(paths=paths)
    mutation_error = resolve_agent_mutation_error(
        snapshot,
        text_token(agent_id),
        action_label=f'lease release for task {args.task_id}',
        coordination_task_ids=[args.task_id],
        force=False,
        force_available=False,
        require_current_heartbeat=True,
        project_awareness_fn=project_agent_awareness,
    )
    if mutation_error:
        return fail(mutation_error)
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


def run_note(args: RuntimeNamespace) -> int:
    """Handle the CLI note command."""
    return lease_runtime.notes_command.run_note(
        args, deps=lease_runtime.lease_support_dependencies()
    )


def run_touch(args: RuntimeNamespace) -> int:
    """Handle the CLI touch command."""
    return lease_runtime.notes_command.run_touch(
        args,
        deps=lease_runtime.lease_support_dependencies(),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _lease_acquire_deps() -> RuntimeNamespace:
    """Return the injected dependency surface for the lease-acquire runtime."""
    support_deps = lease_runtime.lease_support_dependencies()
    return RuntimeNamespace(
        acquire_task_lease=acquire_task_lease,
        ack_agent_observation=ack_agent_observation,
        agent_id_required_message=AGENT_ID_REQUIRED_MESSAGE,
        append_event=append_event,
        claim_coordination_actions_for_task=lease_runtime.coordination_actions.claim_coordination_actions_for_task,
        emit_coordination_action_report=emit_coordination_action_report,
        fail=fail,
        force_note_option=force_note_option,
        get_agent_id=get_agent_id,
        git_status_files=git_status_files,
        lease_force_note_error=_lease_force_note_error,
        lease_force_override_reasons=lease_runtime.coordination_actions.lease_force_override_reasons,
        lease_support_deps=support_deps,
        maybe_bootstrap_lease_acquire=lease_runtime.acquisition_bootstrap.maybe_bootstrap_lease_acquire,
        merge_unique_tokens=merge_list_tokens,
        normalized_force_note=_normalized_force_note,
        project_agent_awareness=project_agent_awareness,
        refresh_agent_presence=refresh_agent_presence,
        resolve_agent_mutation_gate=resolve_agent_mutation_gate,
        resolve_agent_awareness=resolve_agent_awareness,
        resolve_control_plane_snapshot=resolve_control_plane_snapshot,
        resolve_observation_gate_awareness=resolve_observation_gate_awareness,
        shared_paths_or_exit=lease_runtime.mutation_state.shared_paths_or_exit,
        sync_control_plane_views=sync_control_plane_views,
        task_exists=task_exists,
        validate_task_id=validate_task_id,
    )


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
