"""Control-plane task command handlers.

Responsibility: Implement control-plane task CRUD and file sync command behavior.
Usage: Call run_task_add/run_task_update/run_files from CLI wiring.
Boundary: Delegates persistence to state/io helpers; no CLI registration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.commands.operations.observation.command import (
    finalize_agent_observation_sync,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_mutation_error,
)
from di_effect_cli.control_plane.commands.tasking.flows.create import run_task_add_with_deps
from di_effect_cli.control_plane.commands.tasking.flows.files import run_files_with_deps
from di_effect_cli.control_plane.commands.tasking.flows.lifecycle import run_init_with_deps
from di_effect_cli.control_plane.commands.tasking.flows.lifecycle import run_sync_with_deps
from di_effect_cli.control_plane.commands.tasking.flows.status import run_move_with_deps
from di_effect_cli.control_plane.commands.tasking.flows.update import run_task_update_with_deps
from di_effect_cli.control_plane.commands.tasking.validation import args_responsible_agent_id
from di_effect_cli.control_plane.commands.tasking.validation import dependency_reference_error
from di_effect_cli.control_plane.commands.tasking.validation import normalize_task_branch_value
from di_effect_cli.control_plane.commands.tasking.validation import (
    responsible_agent_id_option_provided,
)
from di_effect_cli.control_plane.commands.tasking.validation import shared_coordination_error
from di_effect_cli.control_plane.commands.tasking.validation import task_contract_error
from di_effect_cli.control_plane.commands.tasking.validation import task_responsible_agent_id
from di_effect_cli.control_plane.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.control_plane.core.identity import get_agent_id
from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.core.identity import normalize_task_ids
from di_effect_cli.control_plane.core.identity import validate_task_id
from di_effect_cli.control_plane.core.validation import risk_budget_option
from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_cli.control_plane.git.status import git_status_files
from di_effect_cli.control_plane.io.files import merge_files
from di_effect_cli.control_plane.io.files import normalize_files
from di_effect_cli.control_plane.io.output import fail
from di_effect_cli.control_plane.io.paths import ensure_layout
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.runtime.directives import sync_active_directive
from di_effect_cli.control_plane.state.runtime.observation import ack_agent_observation
from di_effect_cli.control_plane.state.runtime.observation import project_agent_awareness
from di_effect_cli.control_plane.state.storage.events import append_event
from di_effect_cli.control_plane.state.storage.events import load_events
from di_effect_cli.control_plane.state.storage.leases import leases_for_agent
from di_effect_cli.control_plane.state.storage.tasks import build_state
from di_effect_cli.control_plane.state.storage.tasks import task_exists
from di_effect_cli.control_plane.state.views.board import sync_control_plane_views
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_patch
from di_effect_contracts.repo.tasks.acceptance import parse_task_acceptance_input
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_rows,
)
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.control_plane.directives import build_task_directive_kernel_patch
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_init(_args: RuntimeNamespace) -> int:
    """Initialize the control-plane layout and board."""
    return run_init_with_deps(_args, deps=_task_command_deps())


def run_task_add(args: RuntimeNamespace) -> int:
    """Add a new control-plane task."""
    return run_task_add_with_deps(args, deps=_task_command_deps())


def run_task_update(args: RuntimeNamespace) -> int:
    """Update an existing control-plane task."""
    return run_task_update_with_deps(args, deps=_task_command_deps())


def run_move(args: RuntimeNamespace) -> int:
    """Move a task to a new control-plane status."""
    return run_move_with_deps(args, deps=_task_command_deps())


def run_files(args: RuntimeNamespace) -> int:
    """Sync task file lists from CLI input or git status."""
    return run_files_with_deps(args, deps=_task_command_deps())


def run_sync(_args: RuntimeNamespace) -> int:
    """Regenerate the control-plane board view."""
    return run_sync_with_deps(_args, deps=_task_command_deps())


# ============================================================================
# Private Helpers
# ============================================================================


def _task_command_context(
    args: RuntimeNamespace,
) -> Tuple[Optional[RuntimeNamespace], Optional[int]]:
    """Return shared task-command runtime context after precondition checks."""
    paths, exit_code = _shared_paths_or_exit()
    if exit_code is not None:
        return None, exit_code
    error = validate_task_id(args.task_id)
    if error:
        return None, fail(error)
    agent_id = get_agent_id(args)
    if not agent_id:
        return None, fail(AGENT_ID_REQUIRED_MESSAGE)
    return RuntimeNamespace(paths=paths, agent_id=str(agent_id or '').strip()), None


def _shared_paths_or_exit() -> Tuple[RuntimeNamespace, Optional[int]]:
    """Return resolved paths and one fail exit code for shared-checkout conflicts."""
    paths = get_paths()
    session_error = checkout_single_writer_error(paths.root)
    if not session_error:
        return paths, None
    return paths, fail(session_error)


def _directive_adjusted_kernel_metadata(
    task: dict,
    kernel_metadata: dict,
    directive: dict,
) -> dict:
    """Merge the active directive patch onto explicit task-kernel metadata."""
    if not directive:
        return kernel_metadata
    patch = build_task_directive_kernel_patch(task, directive)
    if not patch:
        return kernel_metadata
    merged = dict(kernel_metadata)
    merged.update(patch)
    return merged


def _merged_task_scope(*groups: object) -> List[str]:
    """Merge normalized task-id groups while preserving first-seen order."""
    task_ids: List[str] = []
    seen = set()
    for group in groups:
        for task_id in normalize_task_ids(group):
            if task_id in seen:
                continue
            task_ids.append(task_id)
            seen.add(task_id)
    return task_ids


def _merged_context_scope(
    snapshot: object,
    *,
    task_id: str,
    extra_context_refs: object,
) -> List[str]:
    """Merge task context refs and extra refs while preserving first-seen order."""
    task = {}
    if str(task_id or '').strip():
        task = getattr(snapshot, 'tasks', {}).get(str(task_id or '').strip()) or {}
    task_context_refs = normalize_context_refs(task.get('context_refs'))
    extra_refs = normalize_context_refs(extra_context_refs)
    context_refs: List[str] = []
    seen = set()
    for ref in task_context_refs + extra_refs:
        if ref in seen:
            continue
        context_refs.append(ref)
        seen.add(ref)
    return context_refs


def _task_mutation_observation_error(
    snapshot: object,
    *,
    agent_id: str,
    task_id: str,
    action_label: str,
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
    force: bool,
    force_available: bool,
) -> str:
    """Return one observation freshness error for a task mutation, if present."""
    gate_task_ids = [str(task_id or '').strip()] if str(task_id or '').strip() else []
    return resolve_agent_mutation_error(
        snapshot,
        agent_id,
        action_label=action_label,
        coordination_task_ids=_merged_task_scope(
            gate_task_ids,
            coordination_task_ids,
        ),
        extra_context_refs=_merged_context_scope(
            snapshot,
            task_id=task_id,
            extra_context_refs=extra_context_refs,
        ),
        force=force,
        force_available=force_available,
        require_current_heartbeat=True,
        project_awareness_fn=project_agent_awareness,
    )


def _task_transition_contracts(args: RuntimeNamespace) -> list:
    """Collect optional governed transition contract rows from args."""
    return normalize_transition_contract_rows(getattr(args, 'transitions', None))


def _finalize_task_mutation(
    *,
    agent_id: str,
    paths: object,
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
) -> None:
    """Acknowledge the latest task mutation and refresh derived coordination views."""
    finalize_agent_observation_sync(
        agent_id,
        paths=paths,
        resolve_snapshot_fn=resolve_control_plane_snapshot,
        ack_observation_fn=ack_agent_observation,
        sync_control_plane_views_fn=sync_control_plane_views,
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
        preserve_empty_task_ids=True,
        preserve_empty_context_refs=True,
    )


def _emit_task_report(
    title: str,
    *,
    rows: Optional[List[Tuple[str, object]]] = None,
    bullets: Optional[List[str]] = None,
) -> None:
    """Emit a human-facing task report to stdout."""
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
    """Require one explicit reason when a task enters blocked status."""
    normalized_status = str(status or '').strip().lower()
    if normalized_status != 'blocked':
        return ''
    if str(reason or '').strip():
        return ''
    return 'Blocked status requires --reason.'


def _task_command_deps() -> object:
    """Return the canonical task command module dependency surface."""
    return RuntimeNamespace(
        AGENT_ID_REQUIRED_MESSAGE=AGENT_ID_REQUIRED_MESSAGE,
        blocked_status_reason_error=_blocked_status_reason_error,
        directive_adjusted_kernel_metadata=_directive_adjusted_kernel_metadata,
        emit_task_report=_emit_task_report,
        finalize_task_mutation=_finalize_task_mutation,
        merged_task_scope=_merged_task_scope,
        shared_paths_or_exit=_shared_paths_or_exit,
        task_command_context=_task_command_context,
        task_kernel_metadata=normalize_task_kernel_metadata_patch,
        task_mutation_observation_error=_task_mutation_observation_error,
        task_transition_contracts=_task_transition_contracts,
        ack_agent_observation=ack_agent_observation,
        append_event=append_event,
        args_responsible_agent_id=args_responsible_agent_id,
        build_state=build_state,
        checkout_single_writer_error=checkout_single_writer_error,
        dependency_reference_error=dependency_reference_error,
        ensure_layout=ensure_layout,
        fail=fail,
        get_agent_id=get_agent_id,
        get_paths=get_paths,
        git_status_files=git_status_files,
        leases_for_agent=leases_for_agent,
        load_events=load_events,
        merge_files=merge_files,
        normalize_context_refs=normalize_context_refs,
        normalize_files=normalize_files,
        normalize_task_branch_value=normalize_task_branch_value,
        normalize_task_ids=normalize_task_ids,
        parse_task_acceptance_input=parse_task_acceptance_input,
        project_agent_awareness=project_agent_awareness,
        resolve_control_plane_snapshot=resolve_control_plane_snapshot,
        responsible_agent_id_option_provided=responsible_agent_id_option_provided,
        risk_budget_option=risk_budget_option,
        shared_coordination_error=shared_coordination_error,
        sync_active_directive=sync_active_directive,
        sync_control_plane_views=sync_control_plane_views,
        task_contract_error=task_contract_error,
        task_exists=task_exists,
        task_responsible_agent_id=task_responsible_agent_id,
        typer=typer,
        validate_task_id=validate_task_id,
    )
