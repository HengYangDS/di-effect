"""Lease runtime facade wrappers.

Responsibility: project the dynamic lease dependency surface into injected helpers.
Usage: imported by ``leases.py`` so support runtimes stay monkeypatch-friendly without bloating it.
Boundary: contains only dependency wiring and delegation wrappers; lease command policy stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.commands.lease._mutation_support import (
    _finalize_lease_mutation as _finalize_lease_mutation_impl,
)
from di_effect_cli.agents.commands.lease._mutation_support import (
    _shared_paths_or_exit as _shared_paths_or_exit_impl,
)
from di_effect_cli.agents.commands.lease._runtime_support import (
    _append_coordination_claim_event as _append_coordination_claim_event_impl,
)
from di_effect_cli.agents.commands.lease._runtime_support import (
    _blocking_coordination_actions as _blocking_coordination_actions_impl,
)
from di_effect_cli.agents.commands.lease._runtime_support import (
    _claim_coordination_actions_for_task as _claim_coordination_actions_for_task_impl,
)
from di_effect_cli.agents.commands.lease._runtime_support import (
    _converge_task_to_active_directive as _converge_task_to_active_directive_impl,
)
from di_effect_cli.agents.commands.lease._runtime_support import (
    _directive_alignment_error as _directive_alignment_error_impl,
)
from di_effect_cli.agents.commands.lease._runtime_support import (
    _lease_acquire_precondition_error as _lease_acquire_precondition_error_impl,
)
from di_effect_cli.agents.commands.lease._runtime_support import (
    _lease_coordination_priority_error as _lease_coordination_priority_error_impl,
)
from di_effect_cli.agents.commands.lease._runtime_support import (
    _lease_force_override_reasons as _lease_force_override_reasons_impl,
)
from di_effect_cli.agents.commands.lease._runtime_support import (
    _maybe_bootstrap_lease_acquire as _maybe_bootstrap_lease_acquire_impl,
)
from di_effect_cli.agents.commands.lease.guardrails import lease_dependency_error
from di_effect_cli.agents.commands.lease.guardrails import lease_start_contract_error
from di_effect_cli.agents.core.constants import DEFAULT_LEASE_TTL_MIN
from di_effect_cli.agents.core.identity import normalize_context_refs
from di_effect_cli.agents.core.identity import normalize_task_ids
from di_effect_cli.agents.state.analysis.awareness.model import (
    coordination_action_is_actionable_for_agent,
)
from di_effect_cli.agents.state.runtime.coordination_claims import (
    coordination_action_blocking_claim_owner,
)
from di_effect_cli.agents.state.runtime.coordination_claims import coordination_action_key
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.repo.control_plane.directives import build_task_directive_kernel_patch
from di_effect_tooling.repo.control_plane.directives import evaluate_task_directive_alignment

# ============================================================================
# Types and Constants
# ============================================================================

_COORDINATION_ACTION_PREVIEW_LIMIT = 2
_LEASE_ACQUIRE_WORKTREE_BOOTSTRAP_ENV = 'DI_EFFECT_AGENT_WORKTREE_BOOTSTRAP_ACTIVE'
_LEASE_COMMAND_MODULE = 'di_effect_cli.agents.commands.lease.leases'

# ============================================================================
# Private Helpers
# ============================================================================


def _lease_support_deps() -> SimpleNamespace:
    """Return the dynamic lease dependency surface used by injected helper runtimes."""
    lease_module = importlib.import_module(_LEASE_COMMAND_MODULE)
    return SimpleNamespace(
        AGENT_ID_REQUIRED_MESSAGE=lease_module.AGENT_ID_REQUIRED_MESSAGE,
        DEFAULT_LEASE_TTL_MIN=DEFAULT_LEASE_TTL_MIN,
        _COORDINATION_ACTION_PREVIEW_LIMIT=_COORDINATION_ACTION_PREVIEW_LIMIT,
        _LEASE_ACQUIRE_WORKTREE_BOOTSTRAP_ENV=_LEASE_ACQUIRE_WORKTREE_BOOTSTRAP_ENV,
        _shared_paths_or_exit=lease_module._shared_paths_or_exit,
        ack_agent_observation=lease_module.ack_agent_observation,
        append_event=lease_module.append_event,
        apply_pythonpath=lease_module.apply_pythonpath,
        build_task_directive_kernel_patch=build_task_directive_kernel_patch,
        claim_coordination_actions=lease_module.claim_coordination_actions,
        command_detail=command_detail,
        command_ok=command_ok,
        coordination_action_blocking_claim_owner=coordination_action_blocking_claim_owner,
        coordination_action_is_actionable_for_agent=coordination_action_is_actionable_for_agent,
        coordination_action_key=coordination_action_key,
        checkout_single_writer_error=lease_module.checkout_single_writer_error,
        describe_task_worktree_binding=lease_module.describe_task_worktree_binding,
        emit_coordination_action_report=lease_module.emit_coordination_action_report,
        ensure_task_worktree=lease_module.ensure_task_worktree,
        evaluate_task_directive_alignment=evaluate_task_directive_alignment,
        fail=lease_module.fail,
        get_agent_id=lease_module.get_agent_id,
        get_paths=lease_module.get_paths,
        lease_dependency_error=lease_dependency_error,
        lease_start_contract_error=lease_start_contract_error,
        normalize_context_refs=normalize_context_refs,
        normalize_task_ids=normalize_task_ids,
        project_agent_awareness=lease_module.project_agent_awareness,
        resolve_agent_observation_gate=lease_module.resolve_agent_observation_gate,
        resolve_control_plane_snapshot=lease_module.resolve_control_plane_snapshot,
        run_command=lease_module.run_command,
        sync_control_plane_views=lease_module.sync_control_plane_views,
        touch_lease_file=lease_module.touch_lease_file,
        validate_task_id=lease_module.validate_task_id,
    )


def _shared_paths_or_exit() -> object:
    """Return resolved paths and one fail exit code for shared-checkout conflicts."""
    return _shared_paths_or_exit_impl(deps=_lease_support_deps())


def _finalize_lease_mutation(
    *,
    agent_id: str,
    paths: object,
    coordination_task_ids: object = (),
) -> None:
    """Acknowledge the latest lease mutation and refresh derived views."""
    _finalize_lease_mutation_impl(
        agent_id=agent_id,
        paths=paths,
        coordination_task_ids=coordination_task_ids,
        deps=_lease_support_deps(),
    )


def _converge_task_to_active_directive(
    *,
    task_id: str,
    task: Dict,
    agent_id: str,
    directive: Dict[str, object],
    paths: object,
) -> Dict:
    """Apply the active directive patch to one governed task before leasing."""
    return _converge_task_to_active_directive_impl(
        task_id=task_id,
        task=task,
        agent_id=agent_id,
        directive=directive,
        paths=paths,
        deps=_lease_support_deps(),
    )


def _directive_alignment_error(
    *,
    task_id: str,
    task: Dict,
    directive: Dict[str, object],
) -> str:
    """Return a human-facing error when the active directive still does not align."""
    return _directive_alignment_error_impl(
        task_id=task_id,
        task=task,
        directive=directive,
        deps=_lease_support_deps(),
    )


def _lease_coordination_priority_error(
    *,
    task_id: str,
    agent_id: str,
    snapshot: object,
    force: bool,
) -> str:
    """Return one coordination-priority error before lease acquisition."""
    return _lease_coordination_priority_error_impl(
        task_id=task_id,
        agent_id=agent_id,
        snapshot=snapshot,
        force=force,
        deps=_lease_support_deps(),
    )


def _lease_force_override_reasons(
    *,
    task_id: str,
    agent_id: str,
    snapshot: object,
    awareness: Optional[Dict[str, object]] = None,
) -> List[str]:
    """Return structured override reasons for one forced lease acquisition."""
    return _lease_force_override_reasons_impl(
        task_id=task_id,
        agent_id=agent_id,
        snapshot=snapshot,
        awareness=awareness,
        deps=_lease_support_deps(),
    )


def _claim_coordination_actions_for_task(
    *,
    agent_id: str,
    snapshot: object,
    task_id: str,
    paths: object,
) -> List[Dict[str, object]]:
    """Claim coordination debt that directly targets one leased task."""
    return _claim_coordination_actions_for_task_impl(
        agent_id=agent_id,
        snapshot=snapshot,
        task_id=task_id,
        paths=paths,
        deps=_lease_support_deps(),
    )


def _append_coordination_claim_event(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
    paths: object,
) -> None:
    """Append one coordination-claim event for the claimed action batch."""
    _append_coordination_claim_event_impl(
        actions,
        agent_id=agent_id,
        paths=paths,
        deps=_lease_support_deps(),
    )


def _lease_acquire_precondition_error(
    *,
    task_id: str,
    task: Dict,
    tasks: Dict[str, Dict],
    directive: Dict[str, object],
) -> str:
    """Return the first blocking precondition error before lease acquisition."""
    return _lease_acquire_precondition_error_impl(
        task_id=task_id,
        task=task,
        tasks=tasks,
        directive=directive,
        deps=_lease_support_deps(),
    )


def _maybe_bootstrap_lease_acquire(
    *,
    args: SimpleNamespace,
    agent_id: str,
    task: Optional[Dict],
    paths: object,
) -> Optional[int]:
    """Bootstrap and re-run lease acquisition from the canonical task worktree when needed."""
    return _maybe_bootstrap_lease_acquire_impl(
        args=args,
        agent_id=agent_id,
        task=task,
        paths=paths,
        deps=_lease_support_deps(),
    )


def _blocking_coordination_actions(
    awareness: Dict[str, object],
    *,
    agent_id: str,
) -> List[Dict[str, object]]:
    """Return actionable coordination blockers for one agent-awareness snapshot."""
    return _blocking_coordination_actions_impl(
        awareness,
        agent_id=agent_id,
        deps=_lease_support_deps(),
    )
