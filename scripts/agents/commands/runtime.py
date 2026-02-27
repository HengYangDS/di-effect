"""ACP-2 runtime commands."""

# ============================================================================
# Imports
# ============================================================================

import time
from contextlib import suppress
from datetime import datetime
from datetime import timezone
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List

from scripts.agents.commands.claims import _claim_task
from scripts.agents.commands.claims import _release_task
from scripts.agents.commands.commit import _cmd_commit
from scripts.agents.commands.diagnostics import _cmd_doctor
from scripts.agents.commands.diagnostics import _cmd_focus
from scripts.agents.commands.tasks import _cmd_files
from scripts.agents.core.board import _sync_board
from scripts.agents.core.claims import _claims_for_agent
from scripts.agents.core.claims import _load_claims
from scripts.agents.core.claims import _touch_claim_file
from scripts.agents.core.config import _load_git_config
from scripts.agents.core.config import _load_score_config
from scripts.agents.core.events import _append_event
from scripts.agents.core.events import _load_events
from scripts.agents.core.git import _git_is_clean
from scripts.agents.core.git import _git_status_entries
from scripts.agents.core.paths import _paths
from scripts.agents.core.presence import _write_agent_heartbeat
from scripts.agents.core.score import _analyze_state
from scripts.agents.core.score import _select_candidate
from scripts.agents.core.state import _build_state
from scripts.agents.core.time import _parse_ts
from scripts.agents.core.utils import _fail
from scripts.agents.core.utils import _get_agent_id

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_cmd_autopilot',
    '_cmd_pulse',
    '_cmd_watch',
]

# ============================================================================
# Helpers
# ============================================================================


def _cmd_pulse(args) -> int:
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    return _pulse_agent(agent_id, silent=args.silent, quiet=False)


def _cmd_watch(args) -> int:  # noqa: C901, PLR0912
    interval = max(1, int(args.interval))
    agent_id = _get_agent_id(args)
    quiet = args.quiet or args.daemon
    pulse_enabled = args.pulse
    doctor_enabled = args.doctor
    focus_enabled = args.focus
    board_enabled = args.board
    if args.daemon and not (pulse_enabled or doctor_enabled or focus_enabled or board_enabled):
        pulse_enabled = True
        doctor_enabled = True
    if (args.pulse or args.focus_claim) and not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    cycles = 0
    try:
        while True:
            if pulse_enabled and agent_id:
                _pulse_agent(agent_id, silent=True, quiet=quiet)
            if doctor_enabled:
                if quiet:
                    tasks, _ = _build_state(_load_events())
                    claims = _load_claims()
                    analysis = _analyze_state(tasks, claims)
                    for line in analysis['warnings'][:10]:
                        print('WARN: {0}'.format(line))
                else:
                    _cmd_doctor(SimpleNamespace(json=False))
            if focus_enabled:
                if quiet:
                    tasks, _ = _build_state(_load_events())
                    claims = _load_claims()
                    score_config = _load_score_config(args.score_config)
                    candidate = _select_candidate(
                        tasks,
                        claims,
                        include_stale=args.include_stale,
                        avoid_overlap=args.avoid_overlap,
                        score_config=score_config,
                    )
                    if candidate and args.focus_claim:
                        if candidate['stale'] and not args.force:
                            return _fail(
                                'Recommended task has a stale claim. Use --force to take over.'
                            )
                        if not agent_id:
                            return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
                        _claim_task(candidate['task_id'], agent_id, args.ttl_min, args.force)
                else:
                    focus_args = SimpleNamespace(
                        include_stale=args.include_stale,
                        avoid_overlap=args.avoid_overlap,
                        json=False,
                        explain=False,
                        score_config=args.score_config,
                        claim=args.focus_claim,
                        force=args.force,
                        ttl_min=args.ttl_min,
                        agent=agent_id,
                    )
                    _cmd_focus(focus_args)
            if board_enabled:
                _sync_board()
                board_file = _paths().board_file
                if board_file.exists() and not quiet:
                    print(board_file.read_text(encoding='utf-8'))
            cycles += 1
            if args.max_cycles and cycles >= args.max_cycles:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    return 0


def _cmd_autopilot(args) -> int:  # noqa: C901, PLR0912, PLR0915
    interval = max(1, int(args.interval))
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    max_claims = max(1, int(args.max_claims))
    quiet = args.quiet or args.json_lines
    cycles = 0
    try:
        while True:
            tasks, _ = _build_state(_load_events())
            claims = _load_claims()
            agent_claims = _claims_for_agent(agent_id, claims)

            if len(agent_claims) < max_claims:
                score_config = _load_score_config(args.score_config)
                candidate = _select_candidate(
                    tasks,
                    claims,
                    include_stale=args.include_stale,
                    avoid_overlap=args.avoid_overlap,
                    score_config=score_config,
                )
                if candidate:
                    if candidate['stale'] and not args.force:
                        if not quiet:
                            print(
                                'Skipped stale claim without --force: {0}'.format(
                                    candidate['task_id']
                                )
                            )
                    else:
                        _claim_task(candidate['task_id'], agent_id, args.ttl_min, args.force)
                elif not quiet:
                    print('No eligible tasks found.')

            _pulse_agent(agent_id, silent=True, quiet=quiet)

            git_config = _load_git_config(args.git_config)
            auto_commit = args.auto_commit
            if auto_commit is None:
                auto_commit = bool(git_config.get('auto_commit'))
            auto_push = args.auto_push
            if auto_push is None:
                auto_push = bool(git_config.get('auto_push'))
            auto_commit_plan = args.auto_commit_plan
            if auto_commit_plan is None:
                auto_commit_plan = bool(git_config.get('auto_commit_plan'))
            if not git_config.get('enabled'):
                auto_commit = False
                auto_commit_plan = False
            if auto_commit_plan:
                auto_commit = False
                quiet = True

            git_entries: List[Dict[str, Any]] = []
            git_files: List[str] = []
            if args.sync_files or args.auto_release_idle or auto_commit or auto_commit_plan:
                git_entries = _git_status_entries()
                for entry in git_entries:
                    path = entry.get('path')
                    if path and path not in git_files:
                        git_files.append(path)
            git_clean = _git_is_clean(git_entries, allow_untracked=False)

            if args.sync_files and git_files:
                agent_claims = _claims_for_agent(agent_id, _load_claims())
                if len(agent_claims) == 1:
                    _cmd_files(
                        SimpleNamespace(
                            agent=agent_id,
                            task_id=agent_claims[0]['task_id'],
                            all=False,
                            files='',
                            from_git=True,
                            force=args.force,
                            quiet=True,
                        )
                    )
                elif len(agent_claims) > 1 and not quiet:
                    print('Skipping sync-files with multiple claims.')

            if args.auto_release_idle and git_clean:
                current_tasks, _ = _build_state(_load_events())
                current_claims = _load_claims()
                now = datetime.now(timezone.utc)
                for claim in _claims_for_agent(agent_id, current_claims):
                    task = current_tasks.get(claim['task_id'])
                    if not task:
                        continue
                    updated = _parse_ts(task.get('updated'))
                    if not updated:
                        continue
                    age_min = (now - updated).total_seconds() / 60.0
                    if age_min < args.release_after_min:
                        continue
                    status = task.get('status') or 'next'
                    if args.release_status != 'keep':
                        status = args.release_status
                    _release_task(task['id'], agent_id, status)
                    _append_event(
                        {
                            'type': 'note',
                            'agent': agent_id,
                            'task_id': task['id'],
                            'message': 'auto-release idle ({0:.0f}m)'.format(age_min),
                        }
                    )
                    if not quiet:
                        print('Auto-released idle task {0}.'.format(task['id']))

            if (auto_commit or auto_commit_plan) and git_files:
                agent_claims = _claims_for_agent(agent_id, _load_claims())
                if len(agent_claims) == 1:
                    _cmd_commit(
                        SimpleNamespace(
                            agent=agent_id,
                            task_id='',
                            message='',
                            message_template='',
                            git_config=args.git_config,
                            branch_strategy='',
                            branch_prefix='',
                            push=auto_push,
                            remote='',
                            dry_run=False,
                            plan=auto_commit_plan,
                            json=auto_commit_plan or args.json_lines,
                            json_lines=args.json_lines,
                            error_only=False,
                            json_tag=args.json_tag,
                            quiet=quiet,
                            require_enabled=True,
                        )
                    )
                elif len(agent_claims) > 1 and not quiet:
                    print('Skipping auto-commit with multiple claims.')

            emit_warnings = not (auto_commit_plan or args.json_lines)
            if quiet:
                current_tasks, _ = _build_state(_load_events())
                current_claims = _load_claims()
                if emit_warnings:
                    analysis = _analyze_state(current_tasks, current_claims)
                    for line in analysis['warnings'][:10]:
                        print('WARN: {0}'.format(line))
            elif emit_warnings:
                _cmd_doctor(SimpleNamespace(json=False))

            cycles += 1
            if args.max_cycles and cycles >= args.max_cycles:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    return 0


def _pulse_agent(agent_id: str, silent: bool, quiet: bool = False) -> int:
    with suppress(OSError):
        _write_agent_heartbeat(agent_id)
    claims = _load_claims()
    touched: List[str] = []
    for claim in claims.values():
        if claim.get('agent') != agent_id:
            continue
        path = claim['path']
        try:
            _touch_claim_file(path)
        except OSError:
            continue
        touched.append(claim['task_id'])
    if not touched:
        if not quiet:
            print('No claims found for agent {0}.'.format(agent_id))
        return 0
    if not silent:
        _append_event(
            {
                'type': 'note',
                'agent': agent_id,
                'message': 'pulse: {0}'.format(', '.join(sorted(touched))),
            }
        )
    _sync_board()
    return 0
