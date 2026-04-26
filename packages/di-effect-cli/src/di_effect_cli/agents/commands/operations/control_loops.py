"""Control-plane loop commands.

Responsibility: Run control-plane watch, pulse, and autopilot loops.
Usage: Call runtime handlers from CLI wiring.
Boundary: Operates on control-plane state; does not register CLI commands.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from contextlib import suppress
from datetime import datetime
from inspect import Parameter
from inspect import signature
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.commands.commit.command import run_commit
from di_effect_cli.agents.commands.lease.leases import release_task_lease
from di_effect_cli.agents.commands.lease.leases import run_lease_acquire
from di_effect_cli.agents.commands.operations._control_loop_autopilot import _run_autopilot_loop
from di_effect_cli.agents.commands.operations._control_loop_coordination import (
    _candidate_coordination_actions as _candidate_coordination_actions_impl,
)
from di_effect_cli.agents.commands.operations._control_loop_coordination import (
    _candidate_coordination_line as _candidate_coordination_line_impl,
)
from di_effect_cli.agents.commands.operations._control_loop_coordination import (
    _emit_autopilot_observation_block_report as _emit_autopilot_observation_block_report_impl,
)
from di_effect_cli.agents.commands.operations._control_loop_coordination import (
    _emit_candidate_coordination_report as _emit_candidate_coordination_report_impl,
)
from di_effect_cli.agents.commands.operations._control_loop_runtime import (
    _autopilot_checkout_error as _autopilot_checkout_error_impl,
)
from di_effect_cli.agents.commands.operations._control_loop_runtime import _emit_runtime_report
from di_effect_cli.agents.commands.operations._control_loop_runtime import (
    _finalize_runtime_event_observation as _finalize_runtime_event_observation_impl,
)
from di_effect_cli.agents.commands.operations._control_loop_runtime import (
    _shared_checkout_session_error as _shared_checkout_session_error_impl,
)
from di_effect_cli.agents.commands.operations._control_loop_watch import _run_watch_loop
from di_effect_cli.agents.commands.operations.diagnostics import prioritize_focus_candidate
from di_effect_cli.agents.commands.operations.diagnostics import run_doctor
from di_effect_cli.agents.commands.operations.diagnostics import run_focus
from di_effect_cli.agents.commands.operations.observation import resolve_agent_observation_gate
from di_effect_cli.agents.commands.tasking.tasks import run_files
from di_effect_cli.agents.core.config import load_git_config
from di_effect_cli.agents.core.config import load_score_config
from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.time import parse_ts
from di_effect_cli.agents.core.worktree import checkout_single_writer_error
from di_effect_cli.agents.git.status import git_is_clean
from di_effect_cli.agents.git.status import git_status_entries
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.analysis.control_plane_snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.agents.state.analysis.score import analyze_state
from di_effect_cli.agents.state.analysis.score import select_candidate
from di_effect_cli.agents.state.runtime.observation import ack_agent_observation
from di_effect_cli.agents.state.runtime.observation import project_agent_awareness
from di_effect_cli.agents.state.runtime.observation import refresh_agent_presence
from di_effect_cli.agents.state.storage.events import append_event
from di_effect_cli.agents.state.storage.leases import leases_for_agent
from di_effect_cli.agents.state.storage.leases import load_leases
from di_effect_cli.agents.state.storage.leases import touch_lease_file
from di_effect_cli.agents.state.views.board import sync_control_plane_views
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run_autopilot',
    'run_pulse',
    'run_watch',
]

# ============================================================================
# Public API
# ============================================================================


def run_pulse(args: SimpleNamespace) -> int:
    """Pulse agent heartbeats and refresh lease timestamps.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    paths = get_paths()
    session_error = _shared_checkout_session_error(paths.root)
    if session_error:
        return fail(session_error)
    return _pulse_agent(agent_id, silent=args.silent, quiet=False, paths=paths)


def run_watch(args: SimpleNamespace) -> int:
    """Run the control-plane watch loop.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    return _run_watch_loop(
        args,
        agent_id=get_agent_id(args),
        interval=max(1, int(args.interval)),
        paths=get_paths(),
        shared_checkout_session_error_fn=_shared_checkout_session_error,
        deps=_control_loop_watch_deps(),
    )


def run_autopilot(args: SimpleNamespace) -> int:
    """Run the control-plane autopilot loop.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    paths = get_paths()
    session_error = _shared_checkout_session_error(paths.root)
    if session_error:
        return fail(session_error)
    checkout_error = _autopilot_checkout_error(current_root=paths.root)
    if checkout_error:
        return fail(checkout_error)
    return _run_autopilot_loop(
        args,
        agent_id=agent_id,
        interval=max(1, int(args.interval)),
        max_leases=max(1, int(getattr(args, 'max_leases', 1))),
        quiet=args.quiet or args.json_lines,
        paths=paths,
        shared_checkout_session_error_fn=_shared_checkout_session_error,
        deps=_control_loop_autopilot_deps(),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _control_loop_runtime_deps() -> object:
    """Return the canonical control-loop module dependency surface."""
    return SimpleNamespace(
        ack_agent_observation=ack_agent_observation,
        checkout_single_writer_error=checkout_single_writer_error,
        resolve_control_plane_snapshot=resolve_control_plane_snapshot,
        sync_control_plane_views=sync_control_plane_views,
    )


def _control_loop_watch_deps() -> object:
    """Return the runtime dependency bundle for watch-loop helpers."""
    return SimpleNamespace(
        AGENT_ID_REQUIRED_MESSAGE=AGENT_ID_REQUIRED_MESSAGE,
        _emit_candidate_coordination_report=_emit_candidate_coordination_report,
        _emit_runtime_report=_emit_runtime_report,
        _loop_focus_candidate=_loop_focus_candidate,
        _pulse_agent=_pulse_agent,
        analyze_state=analyze_state,
        emit_line=emit_line,
        fail=fail,
        load_score_config=load_score_config,
        resolve_control_plane_snapshot=resolve_control_plane_snapshot,
        run_doctor=run_doctor,
        run_focus=run_focus,
        run_lease_acquire=run_lease_acquire,
        sync_control_plane_views=sync_control_plane_views,
        time=time,
    )


def _control_loop_autopilot_deps() -> object:
    """Return the runtime dependency bundle for autopilot helpers."""
    return SimpleNamespace(
        _emit_autopilot_observation_block_report=_emit_autopilot_observation_block_report,
        _emit_candidate_coordination_report=_emit_candidate_coordination_report,
        _emit_runtime_report=_emit_runtime_report,
        _finalize_runtime_event_observation=_finalize_runtime_event_observation,
        _loop_focus_candidate=_loop_focus_candidate,
        _pulse_agent=_pulse_agent,
        analyze_state=analyze_state,
        append_event=append_event,
        datetime=datetime,
        fail=fail,
        git_is_clean=git_is_clean,
        git_status_entries=git_status_entries,
        leases_for_agent=leases_for_agent,
        load_git_config=load_git_config,
        load_leases=load_leases,
        load_score_config=load_score_config,
        parse_ts=parse_ts,
        project_agent_awareness=project_agent_awareness,
        release_task_lease=release_task_lease,
        resolve_agent_observation_gate=resolve_agent_observation_gate,
        resolve_control_plane_snapshot=resolve_control_plane_snapshot,
        run_commit=run_commit,
        run_doctor=run_doctor,
        run_files=run_files,
        run_lease_acquire=run_lease_acquire,
        time=time,
    )


def _loop_focus_candidate(
    snapshot: object,
    *,
    agent_id: str,
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
) -> Optional[Dict[str, object]]:
    """Return the focus candidate after coordination-aware prioritization."""
    candidate = _select_focus_candidate(
        select_candidate,
        snapshot.tasks,
        snapshot.leases,
        include_stale=include_stale,
        avoid_overlap=avoid_overlap,
        score_config=score_config,
        task_executions=getattr(snapshot, 'task_executions', {}),
    )
    if not candidate or not str(agent_id or '').strip():
        return candidate
    awareness = project_agent_awareness(
        agent_id,
        snapshot,
        coordination_task_ids=(),
        extra_context_refs=(),
    )
    return prioritize_focus_candidate(
        candidate,
        awareness=awareness,
        snapshot=snapshot,
        tasks=snapshot.tasks,
        leases=snapshot.leases,
        include_stale=include_stale,
        avoid_overlap=avoid_overlap,
        score_config=score_config,
        agent_id=agent_id,
    )


def _select_focus_candidate(
    select_candidate_fn,
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    *,
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
    task_executions: Optional[Dict[str, Dict[str, object]]],
) -> Optional[Dict[str, object]]:
    """Call ``select_candidate`` with execution facts when the callable supports them."""
    kwargs = {
        'include_stale': include_stale,
        'avoid_overlap': avoid_overlap,
        'score_config': score_config,
    }
    if _supports_task_execution_kwarg(select_candidate_fn) and isinstance(task_executions, dict):
        kwargs['task_executions'] = task_executions
    return select_candidate_fn(tasks, leases, **kwargs)


def _supports_task_execution_kwarg(select_candidate_fn) -> bool:
    """Return whether one focus selector accepts ``task_executions`` as a keyword."""
    try:
        params = signature(select_candidate_fn).parameters
    except (TypeError, ValueError):
        return False
    if 'task_executions' in params:
        return True
    return any(param.kind == Parameter.VAR_KEYWORD for param in params.values())


def _pulse_agent(
    agent_id: str,
    *,
    silent: bool,
    quiet: bool = False,
    paths: Optional[object] = None,
) -> int:
    """Refresh agent heartbeat and lease timestamps."""
    runtime_paths = paths or get_paths()
    snapshot = resolve_control_plane_snapshot(paths=runtime_paths)
    with suppress(OSError):
        refresh_agent_presence(agent_id, snapshot=snapshot)
    leases = load_leases(paths=runtime_paths)
    touched: List[str] = []
    for lease in leases.values():
        if lease.get('agent') != agent_id:
            continue
        path = lease['path']
        try:
            touch_lease_file(path, paths=runtime_paths)
        except OSError:
            continue
        touched.append(lease['task_id'])
    if not touched:
        if not quiet:
            _emit_runtime_report(
                'Agent Pulse',
                rows=[('Agent', agent_id)],
                body=['No leases found.'],
            )
        return 0
    if not silent:
        append_event(
            {
                'type': 'note',
                'agent': agent_id,
                'message': 'pulse: {0}'.format(', '.join(sorted(touched))),
            },
            paths=runtime_paths,
        )
        _finalize_runtime_event_observation(
            agent_id,
            paths=runtime_paths,
            coordination_task_ids=touched,
        )
        return 0
    sync_control_plane_views(snapshot=resolve_control_plane_snapshot(paths=runtime_paths))
    return 0


def _finalize_runtime_event_observation(
    agent_id: str,
    *,
    paths: object,
    coordination_task_ids: object = (),
) -> None:
    """Acknowledge runtime-emitted control-plane events and refresh derived views."""
    _finalize_runtime_event_observation_impl(
        agent_id,
        paths=paths,
        coordination_task_ids=coordination_task_ids,
        deps=_control_loop_runtime_deps(),
    )


def _shared_checkout_session_error(current_root: Any = None) -> str:
    """Return shared-worktree agent-session conflicts for the current checkout."""
    return _shared_checkout_session_error_impl(
        current_root=current_root,
        deps=_control_loop_runtime_deps(),
    )


def _emit_candidate_coordination_report(
    prefix: str,
    *,
    snapshot: Optional[object],
    candidate: Optional[Dict[str, object]],
    agent_id: str,
    awareness_override: Optional[Dict[str, object]] = None,
) -> None:
    """Emit one coordination context report for the current candidate."""
    _emit_candidate_coordination_report_impl(
        prefix,
        snapshot=snapshot,
        candidate=candidate,
        agent_id=agent_id,
        awareness_override=awareness_override,
        emit_runtime_report_fn=_emit_runtime_report,
        project_awareness_fn=project_agent_awareness,
    )


def _candidate_coordination_actions(
    snapshot: object,
    *,
    task_id: str,
    agent_id: str,
) -> List[Dict[str, object]]:
    """Return actionable coordination rows for one candidate task."""
    return _candidate_coordination_actions_impl(
        snapshot,
        task_id=task_id,
        agent_id=agent_id,
        project_awareness_fn=project_agent_awareness,
    )


def _candidate_coordination_line(
    action: Dict[str, object],
    *,
    agent_id: str = '',
) -> str:
    """Render one coordination detail line for runtime reports."""
    return _candidate_coordination_line_impl(action, agent_id=agent_id)


def _emit_autopilot_observation_block_report(
    *,
    candidate_task_id: str,
    agent_id: str,
    error: str,
) -> None:
    """Emit one autopilot freshness-block report."""
    _emit_autopilot_observation_block_report_impl(
        candidate_task_id=candidate_task_id,
        agent_id=agent_id,
        error=error,
        emit_runtime_report_fn=_emit_runtime_report,
    )


def _autopilot_checkout_error(*, current_root: Any = None) -> str:
    """Return a fail-fast error when autopilot runs from the primary checkout."""
    return _autopilot_checkout_error_impl(
        current_root=current_root,
        evaluate_primary_worktree_branch_fn=evaluate_primary_worktree_branch,
    )
