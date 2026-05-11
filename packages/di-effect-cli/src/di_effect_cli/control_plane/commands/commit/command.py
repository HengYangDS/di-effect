"""Control-plane git commit command handler.

Responsibility: Apply control-plane git commit policy and emit commit plans or commits.
Usage: Call run_commit() from CLI wiring to enforce commit guardrails.
Boundary: Delegates git operations to control-plane git helpers; no CLI registration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_cli.control_plane.commands.commit.coordination import expected_task_branch
from di_effect_cli.control_plane.commands.commit.coordination import push_cooldown_reason
from di_effect_cli.control_plane.commands.commit.coordination import (
    shared_worktree_branch_switch_error,
)
from di_effect_cli.control_plane.commands.commit.coordination import (
    task_worktree_coordination_error,
)
from di_effect_cli.control_plane.commands.commit.message import build_commit_message
from di_effect_cli.control_plane.commands.commit.plan import build_commit_plan
from di_effect_cli.control_plane.commands.commit.runtime.workflow import run_commit_workflow
from di_effect_cli.control_plane.commands.commit.staging import stage_files
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_mutation_gate,
)
from di_effect_cli.control_plane.core.config import load_git_config
from di_effect_cli.control_plane.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.control_plane.core.identity import get_agent_id
from di_effect_cli.control_plane.core.identity import validate_task_id
from di_effect_cli.control_plane.git.branches import git_checkout_branch
from di_effect_cli.control_plane.git.branches import git_current_branch
from di_effect_cli.control_plane.git.run import git_run
from di_effect_cli.control_plane.git.status import git_has_staged_changes
from di_effect_cli.control_plane.io.files import merge_files
from di_effect_cli.control_plane.io.lock import FileLock
from di_effect_cli.control_plane.io.output import emit_json
from di_effect_cli.control_plane.io.output import fail
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.runtime.observation import ack_agent_observation
from di_effect_cli.control_plane.state.runtime.observation import project_agent_awareness
from di_effect_cli.control_plane.state.runtime.observation import refresh_agent_presence
from di_effect_cli.control_plane.state.storage.events import append_event
from di_effect_cli.control_plane.state.storage.leases import leases_for_agent
from di_effect_cli.control_plane.state.views.board import sync_control_plane_views
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    gated_awareness_payload,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.payload import (
    sync_state_payload,
)
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Public API
# ============================================================================


def run_commit(args: DynamicValue) -> int:
    """Execute the control-plane commit workflow."""
    return run_commit_workflow(args, deps=_command_dependencies())


# ============================================================================
# Private Helpers
# ============================================================================


def _command_dependencies() -> Dict[str, DynamicValue]:
    return {
        'AGENT_ID_REQUIRED_MESSAGE': AGENT_ID_REQUIRED_MESSAGE,
        'FileLock': FileLock,
        'ack_agent_observation': ack_agent_observation,
        'append_event': append_event,
        'build_commit_message': build_commit_message,
        'build_commit_plan': build_commit_plan,
        'command_detail': command_detail,
        'command_ok': command_ok,
        'command_stdout': command_stdout,
        'emit_json': emit_json,
        'emit_report': emit_report,
        'expected_task_branch': expected_task_branch,
        'fail': fail,
        'gated_awareness_payload': gated_awareness_payload,
        'get_agent_id': get_agent_id,
        'get_paths': get_paths,
        'git_checkout_branch': git_checkout_branch,
        'git_current_branch': git_current_branch,
        'git_has_staged_changes': git_has_staged_changes,
        'git_run': git_run,
        'leases_for_agent': leases_for_agent,
        'load_git_config': load_git_config,
        'merge_files': merge_files,
        'project_agent_awareness': project_agent_awareness,
        'push_cooldown_reason': push_cooldown_reason,
        'refresh_agent_presence': refresh_agent_presence,
        'render_report_payload': render_report_payload,
        'resolve_agent_mutation_gate': resolve_agent_mutation_gate,
        'resolve_control_plane_snapshot': resolve_control_plane_snapshot,
        'run_command': run_command,
        'section_payload': section_payload,
        'shared_worktree_branch_switch_error': shared_worktree_branch_switch_error,
        'stage_files': stage_files,
        'sync_state_payload': sync_state_payload,
        'sync_control_plane_views': sync_control_plane_views,
        'task_worktree_coordination_error': task_worktree_coordination_error,
        'validate_task_id': validate_task_id,
    }
