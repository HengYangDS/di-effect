"""Canonical task convergence profile helpers.

Responsibility: assemble one task-level convergence fact pack from continuity, start-contract,
owner-surface, and closeout truth.
Usage: import from scoring, focus, and lease guardrails when one task should be parsed once and
then consumed everywhere.
Boundary: read-only convergence assembly only; no scoring, CLI output, or control-plane mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_cli.control_plane.payload.coercion import object_dict
from di_effect_cli.control_plane.state.analysis.closeout.contract import (
    resolve_task_continuity_closeout_contract,
)
from di_effect_cli.control_plane.state.analysis.closeout.contract import (
    resolve_transition_start_contract,
)
from di_effect_cli.control_plane.state.analysis.closeout.owner_surface import (
    resolve_task_owner_surface_wip,
)
from di_effect_cli.control_plane.state.analysis.closeout.owner_surface import (
    resolve_task_owner_surface_wip_map,
)
from di_effect_cli.control_plane.state.analysis.closeout.plan import (
    resolve_transition_closeout_plan,
)
from di_effect_cli.control_plane.state.analysis.task.completion_claims import (
    completion_claims_from_closeout_plan,
)
from di_effect_cli.control_plane.state.analysis.task.completion_claims import (
    resolve_completion_claim_context,
)
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Public API
# ============================================================================


def resolve_task_convergence_profile(
    snapshot: object | None,
    *,
    task_id: str,
    agent_id: str = '',
) -> dict[str, object]:
    """Return one canonical convergence profile for one snapshot task."""
    token = str(task_id or '').strip()
    if snapshot is None or not token:
        return {}
    paths = getattr(snapshot, 'paths', None)
    if paths is None:
        return {}
    tasks = getattr(snapshot, 'tasks', {})
    tasks = tasks if isinstance(tasks, dict) else {}
    task = tasks.get(token)
    if not isinstance(task, dict):
        return {}
    leases = getattr(snapshot, 'leases', {})
    leases = leases if isinstance(leases, dict) else {}
    executions = getattr(snapshot, 'task_executions', {})
    executions = executions if isinstance(executions, dict) else {}
    return resolve_task_convergence_profile_sources(
        task,
        task_id=token,
        tasks=tasks,
        lease=leases.get(token),
        leases=leases,
        execution=executions.get(token),
        task_executions=executions,
        root=getattr(paths, 'root', None),
        handoffs_dir=getattr(paths, 'handoffs_dir', None),
        agent_id=agent_id,
    )


def resolve_task_convergence_profiles(
    snapshot: object | None,
    *,
    agent_id: str = '',
) -> dict[str, dict[str, object]]:
    """Return canonical convergence profiles for every snapshot task."""
    if snapshot is None:
        return {}
    paths = getattr(snapshot, 'paths', None)
    if paths is None:
        return {}
    tasks = getattr(snapshot, 'tasks', {})
    tasks = tasks if isinstance(tasks, dict) else {}
    leases = getattr(snapshot, 'leases', {})
    leases = leases if isinstance(leases, dict) else {}
    executions = getattr(snapshot, 'task_executions', {})
    executions = executions if isinstance(executions, dict) else {}
    return resolve_task_convergence_profiles_sources(
        tasks=tasks,
        leases=leases,
        task_executions=executions,
        root=getattr(paths, 'root', None),
        handoffs_dir=getattr(paths, 'handoffs_dir', None),
        agent_id=agent_id,
    )


def resolve_task_convergence_profile_sources(
    task: dict[str, object] | None,
    *,
    task_id: str = '',
    tasks: dict[str, dict[str, object]] | None = None,
    lease: dict[str, object] | None = None,
    leases: dict[str, dict[str, object]] | None = None,
    execution: dict[str, object] | None = None,
    task_executions: dict[str, dict[str, object]] | None = None,
    root: Path | None = None,
    handoffs_dir: Path | None = None,
    agent_id: str = '',
) -> dict[str, object]:
    """Return one canonical convergence profile for direct task sources."""
    task_map = tasks if isinstance(tasks, dict) else {}
    lease_map = leases if isinstance(leases, dict) else {}
    execution_map = task_executions if isinstance(task_executions, dict) else {}
    resolved_task = dict(task) if isinstance(task, dict) else {}
    token = str(
        task_id
        or resolved_task.get('id')
        or resolved_task.get('task_id')
        or (execution or {}).get('task_id')
        or (execution or {}).get('subject_id')
        or ''
    ).strip()
    if not resolved_task and token and isinstance(task_map.get(token), dict):
        resolved_task = dict(task_map.get(token) or {})
    resolved_execution = execution if isinstance(execution, dict) else execution_map.get(token)
    resolved_execution = resolved_execution if isinstance(resolved_execution, dict) else {}
    resolved_lease = lease if isinstance(lease, dict) else lease_map.get(token)
    resolved_lease = resolved_lease if isinstance(resolved_lease, dict) else {}
    if not token:
        return {}
    continuity = resolve_task_continuity_closeout_contract(
        task=resolved_task,
        execution=resolved_execution,
        root=root,
        handoffs_dir=handoffs_dir,
    )
    owner_surface_wip = resolve_task_owner_surface_wip(
        task_id=token,
        task=resolved_task,
        tasks=task_map,
        leases=lease_map,
        task_executions=execution_map,
        root=root,
        handoffs_dir=handoffs_dir,
        owner_surface=_continuity_owner_surface(continuity),
    )
    return _task_convergence_profile_payload(
        task_id=token,
        task=resolved_task,
        lease=resolved_lease,
        continuity=continuity,
        owner_surface_wip=owner_surface_wip,
        root=root,
        completion_claim_context=resolve_completion_claim_context(root),
        agent_id=agent_id,
    )


def resolve_task_convergence_profiles_sources(
    *,
    tasks: dict[str, dict[str, object]] | None = None,
    leases: dict[str, dict[str, object]] | None = None,
    task_executions: dict[str, dict[str, object]] | None = None,
    root: Path | None = None,
    handoffs_dir: Path | None = None,
    agent_id: str = '',
) -> dict[str, dict[str, object]]:
    """Return canonical convergence profiles for every direct task source."""
    task_map = tasks if isinstance(tasks, dict) else {}
    lease_map = leases if isinstance(leases, dict) else {}
    execution_map = task_executions if isinstance(task_executions, dict) else {}
    continuity_by_task_id = {
        task_id: resolve_task_continuity_closeout_contract(
            task=task,
            execution=execution_map.get(task_id),
            root=root,
            handoffs_dir=handoffs_dir,
        )
        for task_id, task in sorted(task_map.items())
        if isinstance(task, dict)
    }
    owner_surface_wip_by_task_id = resolve_task_owner_surface_wip_map(
        tasks=task_map,
        leases=lease_map,
        task_executions=execution_map,
        root=root,
        handoffs_dir=handoffs_dir,
        continuity_by_task_id=continuity_by_task_id,
    )
    completion_claim_context = resolve_completion_claim_context(root)
    profiles: dict[str, dict[str, object]] = {}
    for task_id, task in sorted(task_map.items()):
        if not isinstance(task, dict):
            continue
        continuity = continuity_by_task_id.get(task_id)
        continuity = continuity if isinstance(continuity, dict) else {}
        owner_surface_wip = owner_surface_wip_by_task_id.get(task_id)
        owner_surface_wip = owner_surface_wip if isinstance(owner_surface_wip, dict) else {}
        profiles[task_id] = _task_convergence_profile_payload(
            task_id=task_id,
            task=task,
            lease=lease_map.get(task_id),
            continuity=continuity,
            owner_surface_wip=owner_surface_wip,
            root=root,
            completion_claim_context=completion_claim_context,
            agent_id=agent_id,
        )
    return profiles


# ============================================================================
# Private Helpers
# ============================================================================


def _task_convergence_profile_payload(
    *,
    task_id: str,
    task: dict[str, object],
    lease: dict[str, object] | None,
    continuity: dict[str, object],
    owner_surface_wip: dict[str, object],
    root: Path | None,
    completion_claim_context: dict[str, object] | None,
    agent_id: str,
) -> dict[str, object]:
    closeout_contract = object_dict(continuity.get('closeout_contract'))
    start_contract = resolve_transition_start_contract(closeout_contract)
    resolved_lease = lease if isinstance(lease, dict) else {}
    closeout_plan = resolve_transition_closeout_plan(
        closeout_contract,
        task=task,
        task_id=task_id,
        lease=resolved_lease,
        handoff_json_ref=str(continuity.get('handoff_json_ref') or '').strip(),
        handoff_ready=bool(continuity.get('handoff_ready')),
        agent_id=agent_id,
    )
    return {
        'task_id': task_id,
        'start_contract': start_contract,
        'start_gap_fields': text_tokens(start_contract.get('start_gap_fields')),
        'start_ready': bool(start_contract.get('start_ready')),
        'owner_surface_wip': owner_surface_wip,
        'owner_wip_blocking_task_ids': text_tokens(owner_surface_wip.get('wip_blocking_task_ids')),
        'owner_wip_ready': bool(owner_surface_wip.get('wip_cap_ready', True)),
        'closeout_plan': closeout_plan if isinstance(closeout_plan, dict) else {},
        'completion_claims': completion_claims_from_closeout_plan(
            closeout_plan,
            root=root,
            task_branch=text_token(task.get('task_branch')),
            evidence_context=completion_claim_context,
        ),
    }


def _continuity_owner_surface(continuity: dict[str, object]) -> str:
    closeout_contract = object_dict(continuity.get('closeout_contract'))
    return text_token(closeout_contract.get('owner_surface'))
