"""Lease runtime dependency assembly.

Responsibility: build the patchable dependency surface shared by lease runtimes.
Usage: public lease commands call `lease_runtime_dependencies()` before entering runtime code.
Boundary: dependency wiring only; runtime behavior belongs in sibling semantic modules.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module

import di_effect_cli.control_plane.commands.lease._runtime.mutation.state as mutation_runtime
from di_effect_cli.control_plane.commands.lease.guardrails import lease_dependency_error
from di_effect_cli.control_plane.commands.lease.guardrails import lease_start_contract_error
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
from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_cli.control_plane.io.output import fail
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.state.analysis.awareness.model import (
    coordination_action_is_actionable_for_agent,
)
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.runtime.coordination import claim_coordination_actions
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_blocking_claim_owner,
)
from di_effect_cli.control_plane.state.runtime.coordination_claims import coordination_action_key
from di_effect_cli.control_plane.state.runtime.observation import ack_agent_observation
from di_effect_cli.control_plane.state.runtime.observation import project_agent_awareness
from di_effect_cli.control_plane.state.storage.events import append_event
from di_effect_cli.control_plane.state.storage.leases import touch_lease_file
from di_effect_cli.control_plane.state.views.board import sync_control_plane_views
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.repo.control_plane.directives import build_task_directive_kernel_patch
from di_effect_tooling.repo.control_plane.directives import evaluate_task_directive_alignment
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.task_worktree.bootstrap.control import ensure_task_worktree
from di_effect_tooling.repo.task_worktree.branches.identity import describe_task_worktree_binding

# ============================================================================
# Public API
# ============================================================================


def lease_runtime_dependencies() -> RuntimeNamespace:
    """Return the patchable lease command dependency surface."""
    command = _lease_command_module()
    return RuntimeNamespace(
        AGENT_ID_REQUIRED_MESSAGE=getattr(
            command, 'AGENT_ID_REQUIRED_MESSAGE', AGENT_ID_REQUIRED_MESSAGE
        ),
        DEFAULT_LEASE_TTL_MIN=getattr(command, 'DEFAULT_LEASE_TTL_MIN', DEFAULT_LEASE_TTL_MIN),
        coordination_action_preview_limit=getattr(command, 'COORDINATION_ACTION_PREVIEW_LIMIT', 2),
        lease_acquire_worktree_bootstrap_env=getattr(
            command,
            'LEASE_ACQUIRE_WORKTREE_BOOTSTRAP_ENV',
            'DI_EFFECT_AGENT_WORKTREE_BOOTSTRAP_ACTIVE',
        ),
        ack_agent_observation=getattr(command, 'ack_agent_observation', ack_agent_observation),
        append_event=getattr(command, 'append_event', append_event),
        apply_pythonpath=getattr(command, 'apply_pythonpath', apply_pythonpath),
        build_task_directive_kernel_patch=getattr(
            command,
            'build_task_directive_kernel_patch',
            build_task_directive_kernel_patch,
        ),
        checkout_single_writer_error=getattr(
            command,
            'checkout_single_writer_error',
            checkout_single_writer_error,
        ),
        claim_coordination_actions=getattr(
            command, 'claim_coordination_actions', claim_coordination_actions
        ),
        command_detail=getattr(command, 'command_detail', command_detail),
        command_ok=getattr(command, 'command_ok', command_ok),
        coordination_action_blocking_claim_owner=getattr(
            command,
            'coordination_action_blocking_claim_owner',
            coordination_action_blocking_claim_owner,
        ),
        coordination_action_is_actionable_for_agent=getattr(
            command,
            'coordination_action_is_actionable_for_agent',
            coordination_action_is_actionable_for_agent,
        ),
        coordination_action_key=getattr(
            command, 'coordination_action_key', coordination_action_key
        ),
        describe_task_worktree_binding=getattr(
            command,
            'describe_task_worktree_binding',
            describe_task_worktree_binding,
        ),
        emit_coordination_action_report=getattr(
            command,
            'emit_coordination_action_report',
            emit_coordination_action_report,
        ),
        ensure_task_worktree=getattr(command, 'ensure_task_worktree', ensure_task_worktree),
        evaluate_task_directive_alignment=getattr(
            command,
            'evaluate_task_directive_alignment',
            evaluate_task_directive_alignment,
        ),
        fail=getattr(command, 'fail', fail),
        get_agent_id=getattr(command, 'get_agent_id', get_agent_id),
        get_paths=getattr(command, 'get_paths', get_paths),
        lease_dependency_error=getattr(
            command,
            'lease_dependency_error',
            lease_dependency_error,
        ),
        lease_start_contract_error=getattr(
            command,
            'lease_start_contract_error',
            lease_start_contract_error,
        ),
        normalize_context_refs=getattr(command, 'normalize_context_refs', normalize_context_refs),
        normalize_task_ids=getattr(command, 'normalize_task_ids', normalize_task_ids),
        project_agent_awareness=getattr(
            command, 'project_agent_awareness', project_agent_awareness
        ),
        resolve_agent_awareness=getattr(
            command, 'resolve_agent_awareness', resolve_agent_awareness
        ),
        resolve_agent_mutation_error=getattr(
            command,
            'resolve_agent_mutation_error',
            resolve_agent_mutation_error,
        ),
        resolve_agent_mutation_gate=getattr(
            command,
            'resolve_agent_mutation_gate',
            resolve_agent_mutation_gate,
        ),
        resolve_control_plane_snapshot=getattr(
            command,
            'resolve_control_plane_snapshot',
            resolve_control_plane_snapshot,
        ),
        resolve_observation_gate_awareness=getattr(
            command,
            'resolve_observation_gate_awareness',
            resolve_observation_gate_awareness,
        ),
        run_command=getattr(command, 'run_command', run_command),
        shared_paths_or_exit=getattr(
            command,
            'shared_paths_or_exit',
            mutation_runtime.shared_paths_or_exit,
        ),
        sync_control_plane_views=getattr(
            command,
            'sync_control_plane_views',
            sync_control_plane_views,
        ),
        touch_lease_file=getattr(command, 'touch_lease_file', touch_lease_file),
        validate_task_id=getattr(command, 'validate_task_id', validate_task_id),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _lease_command_module() -> object:
    """Return the public lease command module after import-time wiring completes."""
    return import_module('di_effect_cli.control_plane.commands.lease.leases')
