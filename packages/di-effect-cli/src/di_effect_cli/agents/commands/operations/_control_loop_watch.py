"""Control-loop watch helpers.

Responsibility: own watch-loop option resolution, cycle execution, and quiet-mode reporting.
Usage: imported by `control_loops.py` so the public runtime surface stays focused on command entrypoints.
Boundary: private watch-loop orchestration only; pulse and autopilot flows live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.core.validation import force_note_option
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Private Helpers
# ============================================================================


def _run_watch_loop(
    args: SimpleNamespace,
    *,
    agent_id: str,
    interval: int,
    paths: object,
    shared_checkout_session_error_fn,
    deps: object,
) -> int:
    """Run the watch loop until completion or interruption."""
    options = _watch_runtime_options(args)
    if _watch_requires_agent(args, agent_id=agent_id):
        return deps.fail(deps.AGENT_ID_REQUIRED_MESSAGE)
    if options.force_note_error:
        return deps.fail(options.force_note_error)
    cycles = 0
    try:
        while True:
            session_error = shared_checkout_session_error_fn(paths.root)
            if session_error:
                return deps.fail(session_error)
            watch_status = _run_watch_cycle(
                args,
                agent_id=agent_id,
                paths=paths,
                options=options,
                deps=deps,
            )
            if watch_status is not None:
                return watch_status
            cycles += 1
            if args.max_cycles and cycles >= args.max_cycles:
                break
            deps.time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    return 0


def _watch_runtime_options(args: SimpleNamespace) -> SimpleNamespace:
    """Return one normalized watch runtime option bundle."""
    quiet = args.quiet or args.daemon
    pulse_enabled = bool(args.pulse)
    doctor_enabled = bool(args.doctor)
    focus_enabled = bool(args.focus)
    focus_lease_enabled = bool(getattr(args, 'focus_lease', False))
    board_enabled = bool(args.board)
    force = bool(getattr(args, 'force', False))
    force_note = force_note_option(getattr(args, 'force_note', ''))
    if args.daemon and not (pulse_enabled or doctor_enabled or focus_enabled or board_enabled):
        pulse_enabled = True
        doctor_enabled = True
    force_note_error = ''
    if force_note and not focus_lease_enabled:
        force_note_error = '--force-note only applies when --focus-lease is set.'
    elif focus_lease_enabled:
        if force_note and not force:
            force_note_error = '--force-note requires --force.'
        elif force and not force_note:
            force_note_error = (
                'Watch lease acquisition with --force requires --force-note explaining why '
                'this break-glass takeover is necessary now.'
            )
    return SimpleNamespace(
        quiet=quiet,
        pulse_enabled=pulse_enabled,
        doctor_enabled=doctor_enabled,
        focus_enabled=focus_enabled,
        focus_lease_enabled=focus_lease_enabled,
        board_enabled=board_enabled,
        force_note=force_note,
        force_note_error=force_note_error,
    )


def _watch_requires_agent(
    args: SimpleNamespace,
    *,
    agent_id: str,
) -> bool:
    """Return whether the current watch invocation requires an explicit agent id."""
    return bool((args.pulse or bool(getattr(args, 'focus_lease', False))) and not agent_id)


def _run_watch_cycle(
    args: SimpleNamespace,
    *,
    agent_id: str,
    paths: object,
    options: SimpleNamespace,
    deps: object,
) -> Optional[int]:
    """Run one watch cycle and return one terminal status when requested."""
    if options.pulse_enabled and agent_id:
        deps._pulse_agent(agent_id, silent=True, quiet=options.quiet, paths=paths)
    watch_snapshot = _watch_runtime_snapshot(paths=paths, options=options, deps=deps)
    _run_watch_doctor(snapshot=watch_snapshot, paths=paths, options=options, deps=deps)
    watch_status = _run_watch_focus(
        args,
        agent_id=agent_id,
        snapshot=watch_snapshot,
        paths=paths,
        options=options,
        deps=deps,
    )
    if watch_status is not None:
        return watch_status
    _run_watch_board(snapshot=watch_snapshot, paths=paths, options=options, deps=deps)
    return None


def _watch_runtime_snapshot(
    *,
    paths: object,
    options: SimpleNamespace,
    deps: object,
) -> Optional[object]:
    """Return one cached snapshot when quiet-mode watch steps need shared state."""
    if options.quiet and (options.doctor_enabled or options.focus_enabled):
        return deps.resolve_control_plane_snapshot(paths=paths)
    return None


def _run_watch_doctor(
    *,
    snapshot: Optional[object],
    paths: object,
    options: SimpleNamespace,
    deps: object,
) -> None:
    """Emit watch doctor output when the mode is enabled."""
    if not options.doctor_enabled:
        return
    if not options.quiet:
        deps.run_doctor(SimpleNamespace(json=False))
        return
    watch_snapshot = snapshot or deps.resolve_control_plane_snapshot(paths=paths)
    analysis = deps.analyze_state(watch_snapshot.tasks, watch_snapshot.leases)
    warnings = analysis['warnings'][:10]
    if warnings:
        deps._emit_runtime_report('Watch Warnings', bullets=warnings)


def _run_watch_focus(
    args: SimpleNamespace,
    *,
    agent_id: str,
    snapshot: Optional[object],
    paths: object,
    options: SimpleNamespace,
    deps: object,
) -> Optional[int]:
    """Run one focus step for watch mode and optionally lease the chosen task."""
    if not options.focus_enabled:
        return None
    if not options.quiet:
        deps.run_focus(
            SimpleNamespace(
                include_stale=args.include_stale,
                avoid_overlap=args.avoid_overlap,
                json=False,
                explain=False,
                score_config=args.score_config,
                lease=options.focus_lease_enabled,
                force=args.force,
                force_note=options.force_note,
                ttl_minutes=args.ttl_minutes,
                agent=agent_id,
            )
        )
        return None
    watch_snapshot = snapshot or deps.resolve_control_plane_snapshot(paths=paths)
    candidate = _watch_focus_candidate(args, snapshot=watch_snapshot, agent_id=agent_id, deps=deps)
    deps._emit_candidate_coordination_report(
        'Watch',
        snapshot=watch_snapshot,
        candidate=candidate,
        agent_id=agent_id,
    )
    if candidate and bool(getattr(args, 'focus_lease', False)):
        return _run_watch_focus_lease(
            args,
            candidate=candidate,
            agent_id=agent_id,
            options=options,
            deps=deps,
        )
    return None


def _watch_focus_candidate(
    args: SimpleNamespace,
    *,
    snapshot: object,
    agent_id: str,
    deps: object,
) -> Optional[Dict[str, object]]:
    """Return the watch-mode focus candidate."""
    score_config = deps.load_score_config(args.score_config)
    return deps._loop_focus_candidate(
        snapshot,
        agent_id=agent_id,
        include_stale=args.include_stale,
        avoid_overlap=args.avoid_overlap,
        score_config=score_config,
    )


def _run_watch_focus_lease(
    args: SimpleNamespace,
    *,
    candidate: Dict[str, object],
    agent_id: str,
    options: SimpleNamespace,
    deps: object,
) -> Optional[int]:
    """Acquire one lease for the chosen watch candidate when requested."""
    start_gap_fields = _start_contract_gap_fields(candidate)
    if start_gap_fields:
        _emit_watch_start_gate_report(candidate, start_gap_fields=start_gap_fields, deps=deps)
        return None
    owner_wip_blocking_task_ids = _owner_wip_blocking_task_ids(candidate)
    if owner_wip_blocking_task_ids and not bool(getattr(args, 'force', False)):
        _emit_watch_owner_wip_gate_report(
            candidate,
            owner_wip_blocking_task_ids=owner_wip_blocking_task_ids,
            deps=deps,
        )
        return None
    if candidate['stale'] and not args.force:
        return deps.fail('Recommended task has a stale lease. Use --force to take over.')
    if not agent_id:
        return deps.fail(deps.AGENT_ID_REQUIRED_MESSAGE)
    result = deps.run_lease_acquire(
        SimpleNamespace(
            task_id=candidate['task_id'],
            ttl_minutes=args.ttl_minutes,
            force=args.force,
            force_note=options.force_note,
            agent=agent_id,
            sync_files=False,
            bootstrap_worktree=True,
            quiet=True,
        )
    )
    if result != 0:
        return result
    return None


def _start_contract_gap_fields(candidate: Dict[str, object]) -> List[str]:
    """Return normalized start-contract gaps for one runtime candidate."""
    return [
        str(field).strip()
        for field in list(candidate.get('start_gap_fields') or [])
        if str(field).strip()
    ]


def _owner_wip_blocking_task_ids(candidate: Dict[str, object]) -> List[str]:
    """Return normalized owner-surface WIP blockers for one runtime candidate."""
    owner_surface_wip = candidate.get('owner_surface_wip')
    owner_surface_wip = owner_surface_wip if isinstance(owner_surface_wip, dict) else {}
    blocking_task_ids = owner_surface_wip.get('wip_blocking_task_ids')
    if not isinstance(blocking_task_ids, list):
        blocking_task_ids = candidate.get('owner_wip_blocking_task_ids') or []
    return [str(task_id).strip() for task_id in blocking_task_ids if str(task_id).strip()]


def _start_contract_file_manifest(candidate: Dict[str, object]) -> List[str]:
    """Return normalized file-manifest entries from one candidate start contract."""
    start_contract = candidate.get('start_contract')
    start_contract = start_contract if isinstance(start_contract, dict) else {}
    return [
        str(path).strip()
        for path in list(start_contract.get('file_manifest') or [])
        if str(path).strip()
    ]


def _emit_watch_start_gate_report(
    candidate: Dict[str, object],
    *,
    start_gap_fields: List[str],
    deps: object,
) -> None:
    """Emit one quiet-mode start gate report for watch lease attempts."""
    start_contract = candidate.get('start_contract')
    start_contract = start_contract if isinstance(start_contract, dict) else {}
    rows = [('Task', str(candidate.get('task_id') or '').strip()), ('Start ready', False)]
    integration_destination = str(start_contract.get('integration_destination') or '').strip()
    if integration_destination:
        rows.append(('Integrate to', integration_destination))
    body = ['start gaps: {0}'.format(', '.join(start_gap_fields))]
    file_manifest = [
        str(path).strip()
        for path in list(start_contract.get('file_manifest') or [])
        if str(path).strip()
    ]
    if file_manifest:
        body.append('files: {0}'.format(', '.join(file_manifest[:4])))
    body.append('Skipped lease acquisition until the task start contract is complete.')
    deps._emit_runtime_report('Watch Start Gate', rows=rows, body=body)


def _emit_watch_owner_wip_gate_report(
    candidate: Dict[str, object],
    *,
    owner_wip_blocking_task_ids: List[str],
    deps: object,
) -> None:
    """Emit one quiet-mode owner-surface WIP gate report for watch lease attempts."""
    owner_surface_wip = candidate.get('owner_surface_wip')
    owner_surface_wip = owner_surface_wip if isinstance(owner_surface_wip, dict) else {}
    rows = [('Task', str(candidate.get('task_id') or '').strip()), ('Owner WIP ready', False)]
    owner_surface = str(owner_surface_wip.get('owner_surface') or '').strip()
    if owner_surface:
        rows.append(('Owner surface', owner_surface))
    body = ['blocking tasks: {0}'.format(', '.join(owner_wip_blocking_task_ids))]
    file_manifest = _start_contract_file_manifest(candidate)
    if file_manifest:
        body.append('files: {0}'.format(', '.join(file_manifest[:4])))
    body.append('Close or replay the live slice before opening new scope.')
    deps._emit_runtime_report('Watch Owner WIP Gate', rows=rows, body=body)


def _run_watch_board(
    *,
    snapshot: Optional[object],
    paths: object,
    options: SimpleNamespace,
    deps: object,
) -> None:
    """Refresh the board projection and emit it in interactive mode."""
    if not options.board_enabled:
        return
    board_snapshot = snapshot or deps.resolve_control_plane_snapshot(paths=paths)
    deps.sync_control_plane_views(snapshot=board_snapshot)
    board_file = paths.board_file
    if board_file.exists() and not options.quiet:
        deps.emit_line(read_text(board_file, encoding='utf-8'), stream=sys.stdout)
