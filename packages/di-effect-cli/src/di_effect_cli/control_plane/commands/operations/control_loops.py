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
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

import di_effect_cli.control_plane.commands.operations._control_loop.coordination as coordination
import di_effect_cli.control_plane.commands.operations._control_loop.runtime as runtime
from di_effect_cli.control_plane.commands.commit.command import run_commit
from di_effect_cli.control_plane.commands.lease.leases import release_task_lease
from di_effect_cli.control_plane.commands.lease.leases import run_lease_acquire
from di_effect_cli.control_plane.commands.operations._control_loop.autopilot import (
    run_autopilot_loop,
)
from di_effect_cli.control_plane.commands.operations._control_loop.watch import run_watch_loop
from di_effect_cli.control_plane.commands.operations.control_loop_coordination import (
    emit_autopilot_observation_block_report,
)
from di_effect_cli.control_plane.commands.operations.diagnostics.command import (
    prioritize_focus_candidate,
)
from di_effect_cli.control_plane.commands.operations.diagnostics.command import run_doctor
from di_effect_cli.control_plane.commands.operations.diagnostics.command import run_focus
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_awareness,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_observation_gate,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_observation_gate_awareness,
)
from di_effect_cli.control_plane.commands.tasking.tasks import run_files
from di_effect_cli.control_plane.core.config import load_git_config
from di_effect_cli.control_plane.core.config import load_score_config
from di_effect_cli.control_plane.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.control_plane.core.identity import get_agent_id
from di_effect_cli.control_plane.core.time import parse_ts
from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_cli.control_plane.git.status import git_is_clean
from di_effect_cli.control_plane.git.status import git_status_entries
from di_effect_cli.control_plane.io.output import fail
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.analysis.metrics.score import analyze_state
from di_effect_cli.control_plane.state.analysis.metrics.score import select_candidate
from di_effect_cli.control_plane.state.runtime.observation import ack_agent_observation
from di_effect_cli.control_plane.state.runtime.observation import project_agent_awareness
from di_effect_cli.control_plane.state.runtime.observation import refresh_agent_presence
from di_effect_cli.control_plane.state.storage.events import append_event
from di_effect_cli.control_plane.state.storage.leases import leases_for_agent
from di_effect_cli.control_plane.state.storage.leases import load_leases
from di_effect_cli.control_plane.state.storage.leases import touch_lease_file
from di_effect_cli.control_plane.state.views.board import sync_control_plane_views
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.control_plane.convergence import convergence_action_error
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch

# ============================================================================
# Public API
# ============================================================================


def run_pulse(args: RuntimeNamespace) -> int:
    """Pulse agent heartbeats and refresh lease timestamps."""
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    paths = get_paths()
    return _pulse_agent(
        agent_id,
        silent=args.silent,
        quiet=False,
        paths=paths,
        progress=_explicit_progress_from_args(args),
    )


def run_watch(args: RuntimeNamespace) -> int:
    """Run the control-plane watch loop."""
    return run_watch_loop(
        args,
        agent_id=str(get_agent_id(args) or '').strip(),
        interval=max(1, int(args.interval)),
        paths=get_paths(),
        shared_checkout_session_error_fn=shared_checkout_session_error,
        deps=_control_loop_watch_deps(),
    )


def run_autopilot(args: RuntimeNamespace) -> int:
    """Run the control-plane autopilot loop."""
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    paths = get_paths()
    session_error = shared_checkout_session_error(paths.root, current_agent_id=agent_id)
    if session_error:
        return fail(session_error)
    checkout_error = autopilot_checkout_error(current_root=paths.root)
    if checkout_error:
        return fail(checkout_error)
    return run_autopilot_loop(
        args,
        agent_id=agent_id,
        interval=max(1, int(args.interval)),
        max_leases=max(1, int(getattr(args, 'max_leases', 1))),
        quiet=args.quiet or args.json_lines,
        paths=paths,
        shared_checkout_session_error_fn=shared_checkout_session_error,
        deps=_control_loop_autopilot_deps(),
    )


def finalize_runtime_event_observation(
    agent_id: str,
    *,
    paths: DynamicValue,
    coordination_task_ids: object = (),
) -> None:
    """Acknowledge runtime-emitted control-plane events and refresh derived views."""
    runtime.finalize_runtime_event_observation(
        agent_id,
        paths=paths,
        coordination_task_ids=coordination_task_ids,
        deps=_control_loop_runtime_deps(),
    )


def shared_checkout_session_error(
    current_root: object = None, current_agent_id: object = None
) -> str:
    """Return shared-worktree agent-session conflicts for the current checkout."""
    return runtime.shared_checkout_session_error(
        current_root=current_root,
        current_agent_id=current_agent_id,
        deps=_control_loop_runtime_deps(),
    )


def autopilot_checkout_error(*, current_root: object = None) -> str:
    """Return a fail-fast error when autopilot runs from the primary checkout."""
    return runtime.autopilot_checkout_error(
        current_root=current_root,
        evaluate_primary_worktree_branch_fn=evaluate_primary_worktree_branch,
    )


def emit_candidate_coordination_report(
    prefix: str,
    *,
    snapshot: Optional[DynamicValue],
    candidate: Optional[Dict[str, object]],
    agent_id: str,
    awareness_override: Optional[Dict[str, object]] = None,
) -> None:
    """Emit one coordination context report for the current candidate."""
    coordination.emit_candidate_coordination_report(
        prefix,
        snapshot=snapshot,
        candidate=candidate,
        agent_id=agent_id,
        awareness_override=awareness_override,
        emit_runtime_report_fn=runtime.emit_runtime_report,
        resolve_report_awareness_fn=_candidate_report_awareness,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _control_loop_runtime_deps() -> RuntimeNamespace:
    """Return the canonical control-loop module dependency surface."""
    return RuntimeNamespace(
        ack_agent_observation=ack_agent_observation,
        checkout_single_writer_error=checkout_single_writer_error,
        resolve_control_plane_snapshot=resolve_control_plane_snapshot,
        sync_control_plane_views=sync_control_plane_views,
    )


def _candidate_report_awareness(
    snapshot: DynamicValue,
    *,
    task_id: str,
    agent_id: str,
) -> Dict[str, object]:
    """Return one runtime candidate report awareness payload."""
    task_token = str(task_id or '').strip()
    task_ids = [task_token] if task_token else ()
    return resolve_agent_awareness(
        snapshot,
        agent_id,
        action_label='runtime coordination report for {}'.format(task_token or 'candidate'),
        coordination_task_ids=task_ids,
        project_awareness_fn=project_agent_awareness,
    )


def _control_loop_watch_deps() -> RuntimeNamespace:
    """Return the runtime dependency bundle for watch-loop helpers."""
    return RuntimeNamespace(
        AGENT_ID_REQUIRED_MESSAGE=AGENT_ID_REQUIRED_MESSAGE,
        emit_candidate_coordination_report=emit_candidate_coordination_report,
        emit_runtime_report=runtime.emit_runtime_report,
        loop_focus_candidate=_loop_focus_candidate,
        pulse_agent=_pulse_agent,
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


def _control_loop_autopilot_deps() -> RuntimeNamespace:
    """Return the runtime dependency bundle for autopilot helpers."""
    return RuntimeNamespace(
        emit_autopilot_observation_block_report=emit_autopilot_observation_block_report,
        emit_candidate_coordination_report=emit_candidate_coordination_report,
        emit_runtime_report=runtime.emit_runtime_report,
        finalize_runtime_event_observation=finalize_runtime_event_observation,
        loop_focus_candidate=_loop_focus_candidate,
        pulse_agent=_pulse_agent,
        analyze_state=analyze_state,
        append_event=append_event,
        datetime=datetime,
        convergence_action_error=convergence_action_error,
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
        resolve_observation_gate_awareness=resolve_observation_gate_awareness,
        resolve_control_plane_snapshot=resolve_control_plane_snapshot,
        run_commit=run_commit,
        run_doctor=run_doctor,
        run_files=run_files,
        run_lease_acquire=run_lease_acquire,
        time=time,
    )


def _loop_focus_candidate(
    snapshot: DynamicValue,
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
        root=getattr(getattr(snapshot, 'paths', None), 'root', None),
        handoffs_dir=getattr(getattr(snapshot, 'paths', None), 'handoffs_dir', None),
    )
    if not str(agent_id or '').strip():
        return candidate
    awareness = resolve_agent_awareness(
        snapshot,
        agent_id,
        action_label=f'runtime focus report for {agent_id}',
        project_awareness_fn=project_agent_awareness,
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
    select_candidate_fn: Callable[..., Optional[Dict[str, object]]],
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    *,
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
    task_executions: Optional[Dict[str, Dict[str, object]]],
    root: Optional[Path],
    handoffs_dir: Optional[Path],
) -> Optional[Dict[str, object]]:
    """Call ``select_candidate`` with execution facts when the callable supports them."""
    kwargs: Dict[str, object] = {
        'include_stale': include_stale,
        'avoid_overlap': avoid_overlap,
        'score_config': score_config,
    }
    if _supports_select_candidate_kwarg(select_candidate_fn, 'task_executions') and isinstance(
        task_executions, dict
    ):
        kwargs['task_executions'] = task_executions
    if _supports_select_candidate_kwarg(select_candidate_fn, 'root') and root is not None:
        kwargs['root'] = root
    if (
        _supports_select_candidate_kwarg(select_candidate_fn, 'handoffs_dir')
        and handoffs_dir is not None
    ):
        kwargs['handoffs_dir'] = handoffs_dir
    return select_candidate_fn(tasks, leases, **kwargs)


def _supports_select_candidate_kwarg(
    select_candidate_fn: Callable[..., object], kwarg_name: str
) -> bool:
    """Return whether one focus selector accepts one keyword."""
    try:
        params = signature(select_candidate_fn).parameters
    except (TypeError, ValueError):
        return False
    if kwarg_name in params:
        return True
    return any(param.kind == Parameter.VAR_KEYWORD for param in params.values())


def _pulse_agent(
    agent_id: str,
    *,
    silent: bool,
    quiet: bool = False,
    paths: Optional[DynamicValue] = None,
    progress: Optional[Dict[str, object]] = None,
) -> int:
    """Refresh agent heartbeat and lease timestamps."""
    runtime_paths: DynamicValue = paths if paths is not None else get_paths()
    snapshot = resolve_control_plane_snapshot(paths=runtime_paths)
    session_error = shared_checkout_session_error(runtime_paths.root, current_agent_id=agent_id)
    _refresh_pulse_presence(agent_id, snapshot=snapshot, progress=progress)
    post_refresh_snapshot = resolve_control_plane_snapshot(paths=runtime_paths)
    convergence_error = convergence_action_error(
        getattr(post_refresh_snapshot, 'convergence', {}),
        action_label=f'lease pulse for {agent_id}',
    )
    if convergence_error:
        _emit_heartbeat_only_pulse_report(agent_id, convergence_error, quiet=quiet)
        sync_control_plane_views(snapshot=post_refresh_snapshot)
        return 0
    if session_error:
        _emit_heartbeat_only_pulse_report(agent_id, session_error, quiet=quiet)
        return 0
    touched = _touch_agent_lease_files(agent_id, paths=runtime_paths)
    if not touched:
        _emit_no_lease_pulse_report(agent_id, quiet=quiet)
        return 0
    if not silent:
        _record_pulse_event(agent_id, touched, paths=runtime_paths)
        return 0
    sync_control_plane_views(snapshot=resolve_control_plane_snapshot(paths=runtime_paths))
    return 0


def _refresh_pulse_presence(
    agent_id: str,
    *,
    snapshot: DynamicValue,
    progress: Optional[Dict[str, object]],
) -> None:
    """Refresh heartbeat state without claiming checkout mutation ownership."""
    with suppress(OSError):
        refresh_agent_presence(
            agent_id,
            snapshot=snapshot,
            explicit_progress=progress,
            enforce_single_writer=False,
        )


def _emit_heartbeat_only_pulse_report(agent_id: str, reason: str, *, quiet: bool) -> None:
    """Report a heartbeat-only pulse when lease mutation is intentionally skipped."""
    if quiet:
        return
    runtime.emit_runtime_report(
        'Agent Pulse',
        rows=[('Agent', agent_id), ('Lease touch', False)],
        body=[
            reason,
            'Heartbeat refreshed without touching lease timestamps.',
        ],
    )


def _touch_agent_lease_files(agent_id: str, *, paths: DynamicValue) -> List[str]:
    """Touch leases held by one agent and return the affected task ids."""
    touched: List[str] = []
    for lease in load_leases(paths=paths).values():
        if lease.get('agent') != agent_id:
            continue
        try:
            touch_lease_file(lease['path'], paths=paths, current_agent_id=agent_id)
        except OSError:
            continue
        touched.append(lease['task_id'])
    return touched


def _emit_no_lease_pulse_report(agent_id: str, *, quiet: bool) -> None:
    """Report that pulse had no leases to refresh."""
    if quiet:
        return
    runtime.emit_runtime_report(
        'Agent Pulse',
        rows=[('Agent', agent_id)],
        body=['No leases found.'],
    )


def _record_pulse_event(agent_id: str, touched: List[str], *, paths: DynamicValue) -> None:
    """Record a visible pulse event after lease timestamps changed."""
    append_event(
        {
            'type': 'note',
            'agent': agent_id,
            'message': 'pulse: {}'.format(', '.join(sorted(touched))),
        },
        paths=paths,
    )
    finalize_runtime_event_observation(
        agent_id,
        paths=paths,
        coordination_task_ids=touched,
    )


def _explicit_progress_from_args(args: RuntimeNamespace) -> Optional[Dict[str, object]]:
    """Return normalized explicit live-progress fields from pulse arguments."""
    payload: Dict[str, object] = {}
    progress_phase = str(getattr(args, 'progress_phase', '') or '').strip()
    progress_summary = str(getattr(args, 'progress_summary', '') or '').strip()
    progress_next_step = str(getattr(args, 'progress_next_step', '') or '').strip()
    progress_blockers = collect_text_tokens(getattr(args, 'progress_blockers', None))
    progress_owned_paths = collect_text_tokens(getattr(args, 'progress_owned_paths', None))
    progress_evidence_refs = collect_text_tokens(getattr(args, 'progress_evidence_refs', None))
    if progress_phase:
        payload['progress_phase'] = progress_phase
    if progress_summary:
        payload['progress_summary'] = progress_summary
    if progress_next_step:
        payload['progress_next_step'] = progress_next_step
    if progress_blockers:
        payload['progress_blockers'] = progress_blockers
    if progress_owned_paths:
        payload['progress_owned_paths'] = progress_owned_paths
    if progress_evidence_refs:
        payload['progress_evidence_refs'] = progress_evidence_refs
    return payload or None
