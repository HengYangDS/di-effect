"""Control-loop autopilot helpers.

Responsibility: own autopilot-loop cycles, candidate acquisition, git automation, and idle release.
Usage: imported by `control_loops.py` so the public runtime surface stays focused on command entrypoints.
Boundary: private autopilot orchestration only; pulse and watch flows live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import timezone
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.core.validation import force_note_option

# ============================================================================
# Private Helpers
# ============================================================================


def _run_autopilot_loop(
    args: SimpleNamespace,
    *,
    agent_id: str,
    interval: int,
    max_leases: int,
    quiet: bool,
    paths: object,
    shared_checkout_session_error_fn,
    deps: object,
) -> int:
    """Run the autopilot loop until completion or interruption."""
    force_note = force_note_option(getattr(args, 'force_note', ''))
    force_note_error = _autopilot_force_note_error(args, force_note=force_note)
    if force_note_error:
        return deps.fail(force_note_error)
    args.force_note = force_note
    cycles = 0
    try:
        while True:
            session_error = shared_checkout_session_error_fn(paths.root)
            if session_error:
                return deps.fail(session_error)
            cycle_status = _run_autopilot_cycle(
                args,
                agent_id=agent_id,
                max_leases=max_leases,
                quiet=quiet,
                paths=paths,
                deps=deps,
            )
            if cycle_status is not None:
                return cycle_status
            cycles += 1
            if args.max_cycles and cycles >= args.max_cycles:
                break
            deps.time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    return 0


def _run_autopilot_cycle(
    args: SimpleNamespace,
    *,
    agent_id: str,
    max_leases: int,
    quiet: bool,
    paths: object,
    deps: object,
) -> Optional[int]:
    """Run one autopilot cycle."""
    snapshot = deps.resolve_control_plane_snapshot(paths=paths)
    agent_leases = deps.leases_for_agent(agent_id, snapshot.leases)
    if len(agent_leases) < max_leases:
        acquisition_status = _run_autopilot_candidate_acquisition(
            args,
            snapshot=snapshot,
            agent_id=agent_id,
            quiet=quiet,
            deps=deps,
        )
        if acquisition_status is not None:
            return acquisition_status
    deps._pulse_agent(agent_id, silent=True, quiet=quiet, paths=paths)
    git_settings = _autopilot_git_settings(args, quiet=quiet, deps=deps)
    git_state = _autopilot_git_state(args, paths=paths, settings=git_settings, deps=deps)
    _run_autopilot_sync_files(
        args,
        agent_id=agent_id,
        paths=paths,
        git_files=git_state.files,
        quiet=git_settings.quiet,
        deps=deps,
    )
    if args.auto_release_idle and git_state.clean:
        _run_autopilot_auto_release(
            args,
            agent_id=agent_id,
            paths=paths,
            quiet=git_settings.quiet,
            deps=deps,
        )
    _run_autopilot_commit(
        args,
        agent_id=agent_id,
        paths=paths,
        git_files=git_state.files,
        settings=git_settings,
        deps=deps,
    )
    _run_autopilot_warnings(
        paths=paths,
        quiet=git_settings.quiet,
        emit_warnings=not (git_settings.auto_commit_plan or args.json_lines),
        deps=deps,
    )
    return None


def _run_autopilot_candidate_acquisition(
    args: SimpleNamespace,
    *,
    snapshot: object,
    agent_id: str,
    quiet: bool,
    deps: object,
) -> Optional[int]:
    """Acquire one candidate lease when capacity remains."""
    candidate = _autopilot_candidate(args, snapshot=snapshot, agent_id=agent_id, deps=deps)
    observation_gate = _autopilot_observation_gate(
        args,
        snapshot=snapshot,
        agent_id=agent_id,
        candidate=candidate,
        deps=deps,
    )
    if quiet:
        deps._emit_candidate_coordination_report(
            'Autopilot',
            snapshot=snapshot,
            candidate=candidate,
            agent_id=agent_id,
            awareness_override=observation_gate['awareness'] if observation_gate else None,
        )
    return _run_autopilot_candidate_action(
        args,
        candidate=candidate,
        agent_id=agent_id,
        observation_gate=observation_gate,
        quiet=quiet,
        deps=deps,
    )


def _autopilot_candidate(
    args: SimpleNamespace,
    *,
    snapshot: object,
    agent_id: str,
    deps: object,
) -> Optional[Dict[str, object]]:
    """Return the autopilot focus candidate."""
    score_config = deps.load_score_config(args.score_config)
    return deps._loop_focus_candidate(
        snapshot,
        agent_id=agent_id,
        include_stale=args.include_stale,
        avoid_overlap=args.avoid_overlap,
        score_config=score_config,
    )


def _autopilot_observation_gate(
    args: SimpleNamespace,
    *,
    snapshot: object,
    agent_id: str,
    candidate: Optional[Dict[str, object]],
    deps: object,
) -> Optional[Dict[str, object]]:
    """Return the observation freshness gate for one autopilot candidate."""
    candidate_task_id = str(candidate.get('task_id') or '').strip() if candidate else ''
    if not candidate_task_id:
        return None
    return deps.resolve_agent_observation_gate(
        snapshot,
        agent_id,
        action_label='autopilot lease acquisition for task {0}'.format(candidate_task_id),
        coordination_task_ids=[candidate_task_id],
        force=bool(args.force),
        require_current_heartbeat=True,
        project_awareness_fn=deps.project_agent_awareness,
    )


def _run_autopilot_candidate_action(
    args: SimpleNamespace,
    *,
    candidate: Optional[Dict[str, object]],
    agent_id: str,
    observation_gate: Optional[Dict[str, object]],
    quiet: bool,
    deps: object,
) -> Optional[int]:
    """Execute the candidate acquisition decision for one autopilot cycle."""
    if not candidate:
        if not quiet:
            deps._emit_runtime_report('Autopilot', body=['No eligible tasks found.'])
        return None
    start_gap_fields = _start_contract_gap_fields(candidate)
    if start_gap_fields:
        _emit_autopilot_start_gate_report(
            candidate,
            start_gap_fields=start_gap_fields,
            deps=deps,
        )
        return None
    owner_wip_blocking_task_ids = _owner_wip_blocking_task_ids(candidate)
    if owner_wip_blocking_task_ids and not bool(getattr(args, 'force', False)):
        _emit_autopilot_owner_wip_gate_report(
            candidate,
            owner_wip_blocking_task_ids=owner_wip_blocking_task_ids,
            deps=deps,
        )
        return None
    if observation_gate and observation_gate['error']:
        deps._emit_autopilot_observation_block_report(
            candidate_task_id=str(candidate.get('task_id') or '').strip(),
            agent_id=agent_id,
            error=str(observation_gate['error']),
        )
        return None
    if candidate['stale'] and not args.force:
        if not quiet:
            deps._emit_runtime_report(
                'Autopilot',
                rows=[('Task', candidate['task_id'])],
                body=['Skipped stale lease without --force.'],
            )
        return None
    result = deps.run_lease_acquire(
        SimpleNamespace(
            task_id=candidate['task_id'],
            ttl_minutes=args.ttl_minutes,
            force=args.force,
            force_note=getattr(args, 'force_note', ''),
            agent=agent_id,
            sync_files=False,
            bootstrap_worktree=False,
            quiet=quiet,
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


def _emit_autopilot_start_gate_report(
    candidate: Dict[str, object],
    *,
    start_gap_fields: List[str],
    deps: object,
) -> None:
    """Emit one quiet-mode start gate report for autopilot lease attempts."""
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
    deps._emit_runtime_report('Autopilot Start Gate', rows=rows, body=body)


def _emit_autopilot_owner_wip_gate_report(
    candidate: Dict[str, object],
    *,
    owner_wip_blocking_task_ids: List[str],
    deps: object,
) -> None:
    """Emit one quiet-mode owner-surface WIP gate report for autopilot lease attempts."""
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
    deps._emit_runtime_report('Autopilot Owner WIP Gate', rows=rows, body=body)


def _autopilot_git_settings(
    args: SimpleNamespace,
    *,
    quiet: bool,
    deps: object,
) -> SimpleNamespace:
    """Return effective autopilot git automation settings."""
    git_config = deps.load_git_config(args.git_config)
    auto_commit = args.auto_commit
    if auto_commit is None:
        auto_commit = bool(git_config.get('auto_commit'))
    auto_push = args.auto_push
    if auto_push is None:
        auto_push = bool(git_config.get('auto_push'))
    auto_commit_plan = args.auto_commit_plan
    if auto_commit_plan is None:
        auto_commit_plan = bool(git_config.get('auto_commit_plan'))
    effective_quiet = quiet
    if not git_config.get('enabled'):
        auto_commit = False
        auto_commit_plan = False
    if auto_commit_plan:
        auto_commit = False
        effective_quiet = True
    return SimpleNamespace(
        auto_commit=bool(auto_commit),
        auto_push=bool(auto_push),
        auto_commit_plan=bool(auto_commit_plan),
        quiet=effective_quiet,
    )


def _autopilot_force_note_error(args: SimpleNamespace, *, force_note: str) -> str:
    """Return one validation error for autopilot break-glass force-note usage."""
    if force_note and not bool(getattr(args, 'force', False)):
        return '--force-note requires --force.'
    if bool(getattr(args, 'force', False)) and not force_note:
        return (
            'Autopilot --force requires --force-note explaining why this break-glass '
            'lease acquisition is necessary now.'
        )
    return ''


def _autopilot_git_state(
    args: SimpleNamespace,
    *,
    paths: object,
    settings: SimpleNamespace,
    deps: object,
) -> SimpleNamespace:
    """Return current git state needed for automation decisions."""
    git_entries: List[Dict[str, Any]] = []
    git_files: List[str] = []
    if (
        args.sync_files
        or args.auto_release_idle
        or settings.auto_commit
        or settings.auto_commit_plan
    ):
        git_entries = deps.git_status_entries(cwd=paths.root)
        git_files = _unique_git_status_paths(git_entries)
    return SimpleNamespace(
        entries=git_entries,
        files=git_files,
        clean=deps.git_is_clean(git_entries, allow_untracked=False),
    )


def _unique_git_status_paths(git_entries: List[Dict[str, Any]]) -> List[str]:
    """Return unique git status paths while preserving order."""
    git_files: List[str] = []
    for entry in git_entries:
        path = entry.get('path')
        if path and path not in git_files:
            git_files.append(path)
    return git_files


def _run_autopilot_sync_files(
    args: SimpleNamespace,
    *,
    agent_id: str,
    paths: object,
    git_files: List[str],
    quiet: bool,
    deps: object,
) -> None:
    """Synchronize task file ownership from git status when requested."""
    if not args.sync_files or not git_files:
        return
    agent_leases = deps.leases_for_agent(agent_id, deps.load_leases(paths=paths))
    if len(agent_leases) == 1:
        deps.run_files(
            SimpleNamespace(
                agent=agent_id,
                task_id=agent_leases[0]['task_id'],
                all=False,
                files='',
                from_git=True,
                force=args.force,
                quiet=True,
            )
        )
        return
    if len(agent_leases) > 1 and not quiet:
        deps._emit_runtime_report(
            'Autopilot',
            body=['Skipping sync-files with multiple leases.'],
        )


def _run_autopilot_auto_release(
    args: SimpleNamespace,
    *,
    agent_id: str,
    paths: object,
    quiet: bool,
    deps: object,
) -> None:
    """Auto-release idle leases when the working tree is clean."""
    current_snapshot = deps.resolve_control_plane_snapshot(paths=paths)
    now = deps.datetime.now(timezone.utc)
    released_task_ids: List[str] = []
    for lease in deps.leases_for_agent(agent_id, current_snapshot.leases):
        release_candidate = _autopilot_idle_release_candidate(
            args,
            snapshot=current_snapshot,
            lease=lease,
            now=now,
            deps=deps,
        )
        if release_candidate is None:
            continue
        task = release_candidate['task']
        age_min = release_candidate['age_min']
        deps.release_task_lease(task['id'], agent_id, release_candidate['status'])
        deps.append_event(
            {
                'type': 'note',
                'agent': agent_id,
                'task_id': task['id'],
                'message': 'auto-release idle ({0:.0f}m)'.format(age_min),
            },
            paths=paths,
        )
        released_task_ids.append(str(task['id'] or '').strip())
        if not quiet:
            deps._emit_runtime_report(
                'Autopilot',
                rows=[
                    ('Task', task['id']),
                    ('Action', 'auto-release idle'),
                    ('Idle minutes', int(age_min)),
                ],
            )
    if released_task_ids:
        deps._finalize_runtime_event_observation(
            agent_id,
            paths=paths,
            coordination_task_ids=released_task_ids,
        )


def _autopilot_idle_release_candidate(
    args: SimpleNamespace,
    *,
    snapshot: object,
    lease: Dict[str, object],
    now,
    deps: object,
) -> Optional[Dict[str, object]]:
    """Return one idle-release candidate payload for a lease."""
    task = snapshot.tasks.get(lease['task_id'])
    if not task:
        return None
    updated = deps.parse_ts(task.get('updated'))
    if not updated:
        return None
    age_min = (now - updated).total_seconds() / 60.0
    if age_min < args.release_after_min:
        return None
    status = task.get('status') or 'next'
    if args.release_status != 'keep':
        status = args.release_status
    return {
        'task': task,
        'age_min': age_min,
        'status': status,
    }


def _run_autopilot_commit(
    args: SimpleNamespace,
    *,
    agent_id: str,
    paths: object,
    git_files: List[str],
    settings: SimpleNamespace,
    deps: object,
) -> None:
    """Run auto-commit or auto-commit plan when configured."""
    if not git_files or not (settings.auto_commit or settings.auto_commit_plan):
        return
    agent_leases = deps.leases_for_agent(agent_id, deps.load_leases(paths=paths))
    if len(agent_leases) == 1:
        deps.run_commit(
            SimpleNamespace(
                agent=agent_id,
                task_id='',
                message='',
                message_template='',
                git_config=args.git_config,
                branch_strategy='',
                branch_prefix='',
                push=settings.auto_push,
                remote='',
                dry_run=False,
                plan=settings.auto_commit_plan,
                json=settings.auto_commit_plan or args.json_lines,
                json_lines=args.json_lines,
                error_only=False,
                json_tag=args.json_tag,
                quiet=settings.quiet,
                require_enabled=True,
            )
        )
        return
    if len(agent_leases) > 1 and not settings.quiet:
        deps._emit_runtime_report(
            'Autopilot',
            body=['Skipping auto-commit with multiple leases.'],
        )


def _run_autopilot_warnings(
    *,
    paths: object,
    quiet: bool,
    emit_warnings: bool,
    deps: object,
) -> None:
    """Emit autopilot warnings after one cycle when requested."""
    if not emit_warnings:
        return
    if not quiet:
        deps.run_doctor(SimpleNamespace(json=False))
        return
    warning_snapshot = deps.resolve_control_plane_snapshot(paths=paths)
    analysis = deps.analyze_state(warning_snapshot.tasks, warning_snapshot.leases)
    warnings = analysis['warnings'][:10]
    if warnings:
        deps._emit_runtime_report('Autopilot Warnings', bullets=warnings)
