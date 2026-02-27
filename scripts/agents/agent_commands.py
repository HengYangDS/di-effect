"""ACP-2 command implementations."""

import contextlib
import json
import os
import socket
import time
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List

from scripts.agents.agent_commands_commit import _cmd_commit
from scripts.agents.agent_helpers import DEFAULT_CLAIM_TTL_MIN
from scripts.agents.agent_helpers import OVERLAP_PREVIEW_LIMIT
from scripts.agents.agent_helpers import _analyze_state
from scripts.agents.agent_helpers import _append_event
from scripts.agents.agent_helpers import _build_state
from scripts.agents.agent_helpers import _claims_for_agent
from scripts.agents.agent_helpers import _ensure_layout
from scripts.agents.agent_helpers import _fail
from scripts.agents.agent_helpers import _get_agent_id
from scripts.agents.agent_helpers import _git_is_clean
from scripts.agents.agent_helpers import _git_status_entries
from scripts.agents.agent_helpers import _git_status_files
from scripts.agents.agent_helpers import _load_claims
from scripts.agents.agent_helpers import _load_events
from scripts.agents.agent_helpers import _load_git_config
from scripts.agents.agent_helpers import _load_score_config
from scripts.agents.agent_helpers import _merge_files
from scripts.agents.agent_helpers import _normalize_files
from scripts.agents.agent_helpers import _now_ts
from scripts.agents.agent_helpers import _parse_ts
from scripts.agents.agent_helpers import _paths
from scripts.agents.agent_helpers import _read_json
from scripts.agents.agent_helpers import _select_candidate
from scripts.agents.agent_helpers import _status_counts
from scripts.agents.agent_helpers import _sync_board
from scripts.agents.agent_helpers import _task_exists
from scripts.agents.agent_helpers import _touch_claim_file
from scripts.agents.agent_helpers import _validate_task_id


def _cmd_init(_args) -> int:
    _ensure_layout()
    _sync_board()
    return 0


def _cmd_task_add(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    tasks, _ = _build_state(_load_events())
    if args.task_id in tasks:
        return _fail('Task already exists. Use task update instead.')
    files = _normalize_files(args.files)
    if args.files_from_git:
        files = _merge_files(files, _git_status_files())
    event = {
        'type': 'task.add',
        'agent': agent_id,
        'task_id': args.task_id,
        'title': args.title,
        'status': args.status,
        'scope': args.scope,
        'priority': args.priority,
        'files': files,
    }
    _append_event(event)
    _sync_board()
    return 0


def _cmd_task_update(args) -> int:  # noqa: C901
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if not _task_exists(args.task_id):
        return _fail('Task not found. Use task add first.')
    files: List[str] = []
    files_changed = False
    if args.files_from_git:
        files = _merge_files(files, _git_status_files())
        files_changed = True
    if args.files:
        files = _merge_files(files, _normalize_files(args.files))
        files_changed = True
    if not (args.title or args.scope or files_changed or args.priority is not None):
        return _fail('No updates provided. Use --title, --scope, or --files.')
    event = {
        'type': 'task.update',
        'agent': agent_id,
        'task_id': args.task_id,
    }
    if args.title:
        event['title'] = args.title
    if args.scope is not None:
        event['scope'] = args.scope
    if args.priority is not None:
        event['priority'] = args.priority
    if files_changed:
        event['files'] = files
    _append_event(event)
    _sync_board()
    return 0


def _cmd_move(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if not _task_exists(args.task_id):
        return _fail('Task not found. Use task add first.')
    event = {
        'type': 'task.move',
        'agent': agent_id,
        'task_id': args.task_id,
        'status': args.status,
    }
    if args.reason:
        event['reason'] = args.reason
    _append_event(event)
    _sync_board()
    return 0


def _claim_task(task_id: str, agent_id: str, ttl_min: int, force: bool) -> int:
    _ensure_layout()
    claim_path = _paths().claims_dir / '{0}.lock'.format(task_id)
    if claim_path.exists():
        data = _read_json(claim_path) or {}
        if not force:
            return _fail('Task already claimed. Use --force only for stale claims.')
        if not _claim_is_stale(claim_path, data):
            return _fail('Claim is active. Takeover allowed only for stale claims.')
        try:
            claim_path.unlink()
        except OSError:
            return _fail('Failed to remove stale claim.')
    claim = {
        'task_id': task_id,
        'agent': agent_id,
        'created': _now_ts(),
        'touched': _now_ts(),
        'ttl_minutes': ttl_min,
    }
    try:
        with claim_path.open('x', encoding='utf-8') as handle:
            handle.write(json.dumps(claim, ensure_ascii=True, indent=2) + '\n')
    except FileExistsError:
        return _fail('Task already claimed.')
    _append_event(
        {
            'type': 'claim',
            'agent': agent_id,
            'task_id': task_id,
            'ttl_minutes': ttl_min,
        }
    )
    _sync_board()
    return 0


def _release_task(task_id: str, agent_id: str, status: str) -> int:
    claim_path = _paths().claims_dir / '{0}.lock'.format(task_id)
    if not claim_path.exists():
        return _fail('Claim not found.')
    try:
        claim_path.unlink()
    except OSError:
        return _fail('Failed to release claim.')
    event = {
        'type': 'release',
        'agent': agent_id,
        'task_id': task_id,
        'status': status,
    }
    _append_event(event)
    _sync_board()
    return 0


def _cmd_claim(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if not _task_exists(args.task_id):
        return _fail('Task not found. Use task add first.')
    result = _claim_task(args.task_id, agent_id, args.ttl_min, args.force)
    if result != 0 or not args.sync_files:
        return result
    files = _git_status_files()
    if not files:
        print('No git status files found for sync.')
        return result
    event = {
        'type': 'task.update',
        'agent': agent_id,
        'task_id': args.task_id,
        'files': files,
    }
    _append_event(event)
    _sync_board()
    return result


def _cmd_release(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    return _release_task(args.task_id, agent_id, args.status)


def _cmd_note(args) -> int:
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    event = {
        'type': 'note',
        'agent': agent_id,
        'message': args.message,
    }
    if args.task_id:
        event['task_id'] = args.task_id
    _append_event(event)
    _sync_board()
    return 0


def _cmd_touch(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    claim_path = _paths().claims_dir / '{0}.lock'.format(args.task_id)
    if not claim_path.exists():
        return _fail('Claim not found.')
    try:
        _touch_claim_file(claim_path)
    except OSError:
        return _fail('Failed to touch claim.')
    _append_event(
        {
            'type': 'note',
            'agent': _get_agent_id(args) or 'unknown',
            'task_id': args.task_id,
            'message': 'touched claim',
        }
    )
    _sync_board()
    return 0


def _cmd_files(args) -> int:  # noqa: C901, PLR0911
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    tasks, _ = _build_state(_load_events())
    claims = _load_claims()
    target_task_ids: List[str] = []
    if args.task_id:
        target_task_ids = [args.task_id]
    else:
        agent_claims = _claims_for_agent(agent_id, claims)
        if not agent_claims:
            return _fail('No claims found for agent {0}.'.format(agent_id))
        if not args.all and len(agent_claims) > 1:
            summary = ', '.join(sorted([claim['task_id'] for claim in agent_claims]))
            return _fail('Multiple claims found. Use --task or --all. Claims: {0}'.format(summary))
        target_task_ids = [claim['task_id'] for claim in agent_claims]
    if args.from_git and len(target_task_ids) > 1:
        return _fail('Refusing to apply git status files to multiple tasks. Use --task.')
    updated = 0
    for task_id in target_task_ids:
        error = _validate_task_id(task_id)
        if error:
            return _fail(error)
        if task_id not in tasks:
            return _fail('Task {0} not found. Use task add first.'.format(task_id))
        claim = claims.get(task_id)
        if claim and claim.get('agent') != agent_id and not args.force:
            return _fail(
                'Task {0} is claimed by {1}. Use --force to proceed.'.format(
                    task_id,
                    claim.get('agent'),
                )
            )
        if claim and claim.get('stale') and not args.force:
            return _fail('Claim for {0} is stale. Use --force to proceed.'.format(task_id))
        files = _normalize_files(args.files)
        if args.from_git:
            files = _merge_files(files, _git_status_files())
        if not files:
            return _fail('No files to record. Provide --files or use --from-git.')
        existing = tasks[task_id].get('files') or []
        files = _merge_files(existing, files)
        event = {
            'type': 'task.update',
            'agent': agent_id,
            'task_id': task_id,
            'files': files,
        }
        _append_event(event)
        updated += 1
    _sync_board()
    if not args.quiet:
        print('Updated files for {0} task(s).'.format(updated))
    return 0


def _cmd_sync(_args) -> int:
    _sync_board()
    return 0


def _cmd_status(_args) -> int:
    _sync_board()
    board_file = _paths().board_file
    if board_file.exists():
        print(board_file.read_text(encoding='utf-8'))
    return 0


def _cmd_doctor(args) -> int:
    _sync_board()
    tasks, _ = _build_state(_load_events())
    claims = _load_claims()
    counts = _status_counts(tasks)
    analysis = _analyze_state(tasks, claims)
    json_lines = getattr(args, 'json_lines', False)
    if json_lines:
        args.json = True
    if args.json:

        def emit_json(payload: Dict[str, Any]) -> None:
            if json_lines:
                print(json.dumps(payload, ensure_ascii=True, separators=(',', ':')))
            else:
                print(json.dumps(payload, ensure_ascii=True, indent=2))

        payload = {
            'summary': {
                'total': sum(counts.values()),
                'now': counts['now'],
                'next': counts['next'],
                'blocked': counts['blocked'],
                'done': counts['done'],
                'claims': len(claims),
                'stale_claims': len([c for c in claims.values() if c.get('stale')]),
            },
            'warnings': analysis['warnings'],
            'suggestions': analysis['suggestions'],
        }
        emit_json(payload)
        return 0

    print('Summary')
    print('- tasks: {0}'.format(sum(counts.values())))
    print('- now: {0}'.format(counts['now']))
    print('- next: {0}'.format(counts['next']))
    print('- blocked: {0}'.format(counts['blocked']))
    print('- done: {0}'.format(counts['done']))
    print(
        '- claims: {0} (stale: {1})'.format(
            len(claims),
            len([c for c in claims.values() if c.get('stale')]),
        )
    )
    print('Warnings')
    if analysis['warnings']:
        for line in analysis['warnings'][:10]:
            print('- {0}'.format(line))
    else:
        print('- (none)')
    print('Suggestions')
    if analysis['suggestions']:
        for line in analysis['suggestions'][:10]:
            print('- {0}'.format(line))
    else:
        print('- (none)')
    return 0


def _cmd_focus(args) -> int:  # noqa: C901
    tasks, _ = _build_state(_load_events())
    if not tasks:
        print('No tasks available.')
        return 1
    json_lines = getattr(args, 'json_lines', False)
    if json_lines:
        args.json = True
    claims = _load_claims()
    score_config = _load_score_config(args.score_config)
    candidate = _select_candidate(
        tasks,
        claims,
        include_stale=args.include_stale,
        avoid_overlap=args.avoid_overlap,
        score_config=score_config,
    )
    if not candidate:
        print('No eligible tasks found.')
        return 1
    overlap = candidate.get('overlap') or []

    def emit_json(payload: Dict[str, Any]) -> None:
        if json_lines:
            print(json.dumps(payload, ensure_ascii=True, separators=(',', ':')))
        else:
            print(json.dumps(payload, ensure_ascii=True, indent=2))

    if args.json:
        payload = dict(candidate)
        payload['claimed'] = False
    else:
        summary = 'score {0}'.format(candidate['score'])
        if overlap:
            preview = ', '.join(overlap[:OVERLAP_PREVIEW_LIMIT])
            if len(overlap) > OVERLAP_PREVIEW_LIMIT:
                preview = '{0}, ...'.format(preview)
            summary = '{0}; overlap: {1}'.format(summary, preview)
        print('Recommended: {0} ({1})'.format(candidate['task_id'], summary))
        if args.explain:
            for reason in candidate.get('reasons') or []:
                print('- {0}'.format(reason))
    if not args.claim:
        if args.json:
            emit_json(payload)
        return 0
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if candidate['stale'] and not args.force:
        return _fail('Recommended task has a stale claim. Use --force to take over.')
    result = _claim_task(candidate['task_id'], agent_id, args.ttl_min, args.force)
    if args.json:
        payload['claimed'] = result == 0
        emit_json(payload)
    return result


def _cmd_pulse(args) -> int:
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    return _pulse_agent(agent_id, silent=args.silent, quiet=False)


def _safe_agent_filename(agent_id: str) -> str:
    if not agent_id:
        return 'agent'
    safe = []
    for char in agent_id:
        if char.isalnum() or char in ('-', '_', '.'):
            safe.append(char)
        else:
            safe.append('_')
    return ''.join(safe) or 'agent'


def _write_agent_heartbeat(agent_id: str) -> None:
    paths = _paths()
    agents_dir = paths.base_dir / 'agents'
    agents_dir.mkdir(parents=True, exist_ok=True)
    payload: Dict[str, Any] = {
        'agent_id': agent_id,
        'ts': _now_ts(),
        'pid': os.getpid(),
        'host': socket.gethostname(),
    }
    provider = os.environ.get('AGENT_PROVIDER')
    if provider:
        payload['provider'] = provider
    model = os.environ.get('AGENT_MODEL')
    if model:
        payload['model'] = model
    capabilities = os.environ.get('AGENT_CAPABILITIES')
    if capabilities:
        payload['capabilities'] = capabilities
    path = agents_dir / '{0}.json'.format(_safe_agent_filename(agent_id))
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')


def _pulse_agent(agent_id: str, silent: bool, quiet: bool = False) -> int:
    with contextlib.suppress(OSError):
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


def _claim_is_stale(path: Path, data: Dict) -> bool:
    ttl = int(data.get('ttl_minutes') or DEFAULT_CLAIM_TTL_MIN)
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > ttl * 60
