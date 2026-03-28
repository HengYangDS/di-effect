"""Control-plane git commit command handler.

Responsibility: Apply control-plane git commit policy and emit commit plans or commits.
Usage: Call run_commit() from CLI wiring to enforce commit guardrails.
Boundary: Delegates git operations to control-plane git helpers; no CLI registration.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.commands.commit.message import build_commit_message
from di_effect_cli.agents.commands.commit.plan import build_commit_plan
from di_effect_cli.agents.commands.commit.staging import stage_files
from di_effect_cli.agents.core.config import load_git_config
from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.constants import OVERLAP_PREVIEW_LIMIT
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import validate_task_id
from di_effect_cli.agents.core.time import parse_ts
from di_effect_cli.agents.git.branches import git_checkout_branch
from di_effect_cli.agents.git.branches import git_current_branch
from di_effect_cli.agents.git.branches import normalize_branch_name
from di_effect_cli.agents.git.run import git_run
from di_effect_cli.agents.git.status import git_has_staged_changes
from di_effect_cli.agents.io.files import merge_files
from di_effect_cli.agents.io.lock import FileLock
from di_effect_cli.agents.io.output import emit_json
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import claims_for_agent
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.events import append_event
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.tasks import build_state
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.process.commands import run_command

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run_commit',
]

# ============================================================================
# Public API
# ============================================================================


def run_commit(args: Any) -> int:  # noqa: C901, PLR0911, PLR0912, PLR0915
    """Execute the control-plane commit workflow.

    Args:
        args (Any): CLI argument namespace for commit options.

    Returns:
        int: Exit code.
    """
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    if not hasattr(args, 'json'):
        args.json = False
    if not hasattr(args, 'json_lines'):
        args.json_lines = False
    if not hasattr(args, 'error_only'):
        args.error_only = False
    if not hasattr(args, 'json_tag'):
        args.json_tag = ''
    config = load_git_config(args.git_config)
    if args.json_lines or args.error_only:
        args.json = True
    if args.plan:
        args.dry_run = True
    if args.branch_strategy:
        config['branch_strategy'] = args.branch_strategy
    if args.branch_prefix:
        config['branch_prefix'] = args.branch_prefix
    if args.message_template:
        config['commit_message_template'] = args.message_template
    if args.remote:
        config['remote'] = args.remote
    if args.push is not None:
        config['push'] = args.push

    json_context: Dict[str, Any] = {'agent_id': agent_id}
    if args.json_tag:
        json_context['tag'] = args.json_tag

    def quiet_fail(message: str, *, benign: bool = False) -> int:
        """Emit failure output and return an exit code.

        Args:
            message (str): Failure message to emit.
            benign (bool): Whether to treat the failure as a benign skip.

        Returns:
            int: Exit code.
        """
        if args.json:
            payload: Dict[str, Any] = dict(json_context)
            if benign:
                if args.error_only:
                    return 0
                payload.update({'ok': True, 'skipped': True, 'reason': message})
                emit_json(payload, json_lines=args.json_lines)
                return 0
            payload.update({'ok': False, 'error': message})
            emit_json(payload, json_lines=args.json_lines)
            return 1
        if args.quiet:
            return 0 if benign else 1
        return fail(message)

    def resolve_pre_commit_command(command: Any) -> List[str]:
        """Normalize a configured pre-commit command into argv tokens.

        Args:
            command (Any): Command string or sequence from config.

        Returns:
            List[str]: Parsed argument list.
        """
        if isinstance(command, (list, tuple)):
            return [str(item) for item in command if str(item)]
        if isinstance(command, str):
            return [item for item in shlex.split(command) if item]
        return [str(command)]

    if args.require_enabled and (not config.get('enabled') or not config.get('auto_commit')):
        return quiet_fail('Git auto-commit is disabled in config.', benign=True)

    events = load_events()
    tasks, _ = build_state(events)
    claims = load_claims()

    task_id = args.task_id
    if not task_id:
        agent_claims = claims_for_agent(agent_id, claims)
        if not agent_claims:
            return quiet_fail('No claims found for agent {0}.'.format(agent_id), benign=True)
        if len(agent_claims) > 1:
            summary = ', '.join(sorted([claim['task_id'] for claim in agent_claims]))
            return quiet_fail('Multiple claims found. Use --task. Claims: {0}'.format(summary))
        task_id = agent_claims[0]['task_id']

    error = validate_task_id(task_id)
    if error:
        return quiet_fail(error)
    task = tasks.get(task_id)
    if task is None:
        return quiet_fail('Task {0} not found. Use task add first.'.format(task_id))
    task_data: Dict[str, Any] = task
    claim = claims.get(task_id)
    if config.get('require_claim'):
        if not claim:
            return quiet_fail('Task {0} is not claimed. Claim it first.'.format(task_id))
        if claim.get('agent') != agent_id:
            return quiet_fail('Task {0} is claimed by {1}.'.format(task_id, claim.get('agent')))
        if claim.get('stale'):
            return quiet_fail('Claim for {0} is stale. Refresh or take over.'.format(task_id))

    if args.require_enabled:
        status = task.get('status') or 'next'
        allowed_status = config.get('commit_on_status') or []
        if allowed_status and status not in allowed_status:
            return quiet_fail(
                'Task status {0} is not eligible for auto-commit.'.format(status), benign=True
            )

    title = task.get('title') or ''
    if title == 'UNDEFINED':
        title = task_id
    scope = task.get('scope') or ''
    commit_type = str(task.get('commit_type') or '').strip()
    if not commit_type:
        commit_type = str(config.get('commit_type_default') or '').strip()
    if commit_type:
        commit_type = commit_type.lower()
    status = task.get('status') or 'next'
    priority = task.get('priority') or 0
    json_context.update(
        {
            'task_id': task_id,
            'status': status,
            'scope': scope,
            'priority': priority,
        }
    )

    values = {
        'task_id': task_id,
        'title': title,
        'scope': _format_scope_token(scope),
        'scope_raw': scope,
        'type': commit_type,
        'commit_type': commit_type,
        'agent_id': agent_id,
        'status': status,
        'priority': priority,
    }
    try:
        subject, body = build_commit_message(args, config, values)
    except ValueError as exc:
        return quiet_fail(str(exc))
    with FileLock(get_paths().git_lock_file):
        if config.get('require_index_clean') and git_has_staged_changes():
            return quiet_fail('Staged changes present; commit or reset the index first.')
        plan, error_message = build_commit_plan(
            task_data,
            config,
            task_id=task_id,
            tasks=tasks,
            claims=claims,
        )
        if error_message:
            return quiet_fail(error_message, benign=True)
        if plan is None:
            return quiet_fail('Commit plan missing.', benign=True)
        plan_data: Dict[str, Any] = plan

        if config.get('pre_commit_commands') and not args.dry_run:
            for command in config.get('pre_commit_commands') or []:
                if not command:
                    continue
                command_args = resolve_pre_commit_command(command)
                if not command_args:
                    continue
                result = run_command(
                    command_args,
                    cwd=get_paths().root,
                    check=False,
                )
                if result.returncode != 0:
                    return quiet_fail('Pre-commit command failed: {0}'.format(command))
            plan, error_message = build_commit_plan(
                task_data,
                config,
                task_id=task_id,
                tasks=tasks,
                claims=claims,
            )
            if error_message:
                return quiet_fail(error_message, benign=True)
            if plan is None:
                return quiet_fail('Commit plan missing.', benign=True)
        branch_strategy = config.get('branch_strategy') or 'agent'
        branch_name = None
        if branch_strategy != 'none':
            if branch_strategy == 'agent':
                branch_segment = agent_id
            elif branch_strategy == 'task':
                branch_segment = task_id
            else:
                return quiet_fail('Unsupported branch strategy: {0}.'.format(branch_strategy))
            branch_name = '{0}/{1}'.format(
                config.get('branch_prefix') or 'agents',
                normalize_branch_name(branch_segment),
            )
            current_branch = git_current_branch()
            branch_switch_error = _shared_worktree_branch_switch_error(
                agent_id=agent_id,
                task_id=task_id,
                current_branch=current_branch,
                target_branch=branch_name,
                claims=claims,
                enabled=bool(config.get('protect_shared_worktree_branch_switch', True)),
            )
            if branch_switch_error:
                return quiet_fail(branch_switch_error, benign=True)
            if current_branch != branch_name and not git_checkout_branch(branch_name):
                return quiet_fail('Failed to switch to branch {0}.'.format(branch_name))

        push_deferred_reason = ''
        if config.get('push'):
            push_deferred_reason = _push_cooldown_reason(
                events=events,
                task_id=task_id,
                agent_id=agent_id,
                cooldown_seconds=int(config.get('push_cooldown_seconds') or 0),
            )

        if config.get('sync_files_on_commit'):
            existing_files = task_data.get('files') or []
            merged_files = merge_files(existing_files, plan_data['candidates'])
            if merged_files != existing_files:
                append_event(
                    {
                        'type': 'task.update',
                        'agent': agent_id,
                        'task_id': task_id,
                        'files': merged_files,
                    }
                )
                sync_board()

        if args.dry_run:
            if args.json:
                if args.error_only:
                    return 0
                payload = dict(json_context)
                payload.update(
                    {
                        'ok': True,
                        'plan': True,
                        'files': plan_data['candidates'],
                        'total_lines': plan_data['total_lines'],
                        'branch': branch_name,
                        'message': {
                            'subject': subject,
                            'body': body,
                        },
                        'push': bool(config.get('push')) and not push_deferred_reason,
                        'push_deferred_reason': push_deferred_reason,
                    }
                )
                emit_json(payload, json_lines=args.json_lines)
                return 0
            if not args.quiet:
                emit_report(
                    _render_commit_plan_report(
                        task_id=task_id,
                        candidates=plan_data['candidates'],
                        total_lines=plan_data['total_lines'],
                        branch_name=branch_name,
                        subject=subject,
                        body=body,
                        push=bool(config.get('push')) and not push_deferred_reason,
                        push_reason=push_deferred_reason,
                    )
                )
            return 0

        added, add_error = stage_files(plan_data['candidates'])
        if not added:
            return quiet_fail('Git add failed: {0}'.format(add_error))

        commit_args = ['commit', '-m', subject]
        if body:
            commit_args.extend(['-m', body])
        commit_result = git_run(commit_args)
        if not commit_result or commit_result.returncode != 0:
            stderr = commit_result.stderr.strip() if commit_result else 'git commit failed'
            return quiet_fail('Git commit failed: {0}'.format(stderr))

        sha_result = git_run(['rev-parse', 'HEAD'])
        commit_sha = sha_result.stdout.strip() if sha_result and sha_result.returncode == 0 else ''
        if commit_sha:
            append_event(
                {
                    'type': 'note',
                    'agent': agent_id,
                    'task_id': task_id,
                    'message': 'commit {0}'.format(commit_sha[:12]),
                }
            )

        pushed = False
        if config.get('push') and not push_deferred_reason:
            remote = config.get('remote') or 'origin'
            push_result = git_run(['push', remote, 'HEAD'])
            if not push_result or push_result.returncode != 0:
                stderr = push_result.stderr.strip() if push_result else 'git push failed'
                return quiet_fail('Git push failed: {0}'.format(stderr))
            append_event(
                {
                    'type': 'note',
                    'agent': agent_id,
                    'task_id': task_id,
                    'message': 'push {0}'.format(remote),
                }
            )
            pushed = True
        if args.json:
            if args.error_only:
                return 0
            payload = dict(json_context)
            payload.update(
                {
                    'ok': True,
                    'plan': False,
                    'files': plan_data['candidates'],
                    'total_lines': plan_data['total_lines'],
                    'branch': branch_name,
                    'message': {
                        'subject': subject,
                        'body': body,
                    },
                    'sha': commit_sha,
                    'push': pushed,
                    'push_deferred_reason': push_deferred_reason,
                    'remote': config.get('remote') or 'origin',
                }
            )
            emit_json(payload, json_lines=args.json_lines)
        return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _format_scope_token(scope: str) -> str:
    """Return a formatted scope token for Conventional Commit headers.

    Args:
        scope (str): Raw scope string.

    Returns:
        str: Formatted scope token or empty string.
    """
    scope = scope.strip()
    if not scope:
        return ''
    return '({0})'.format(scope)


def _render_commit_plan_report(
    *,
    task_id: str,
    candidates: List[str],
    total_lines: int,
    branch_name: Any,
    subject: str,
    body: str,
    push: Any,
    push_reason: str,
) -> str:
    summary_rows = [
        ('Task', task_id),
        ('Files', len(candidates)),
        ('Lines', total_lines),
        ('Branch', branch_name or '-'),
        ('Push', push),
    ]
    if push_reason:
        summary_rows.append(('Push Gate', push_reason))
    return render_report(
        'Commit Plan',
        [
            render_section(
                'Summary',
                rows=summary_rows,
            ),
            render_section('Files', bullets=candidates or ['(none)']),
            render_section(
                'Commit Message',
                rows=[('Subject', subject)],
                body=[body.replace('\n', '; ')] if body else [],
            ),
        ],
    )


def _shared_worktree_branch_switch_error(
    *,
    agent_id: str,
    task_id: str,
    current_branch: Any,
    target_branch: str,
    claims: Dict[str, Dict[str, Any]],
    enabled: bool,
) -> str:
    if not enabled:
        return ''
    if not current_branch or current_branch == target_branch:
        return ''
    foreign_claims = []
    for foreign_task_id in sorted(claims):
        claim = claims[foreign_task_id]
        if claim.get('stale'):
            continue
        if foreign_task_id == task_id:
            continue
        if claim.get('agent') == agent_id:
            continue
        foreign_claims.append('{0}({1})'.format(foreign_task_id, claim.get('agent') or 'unknown'))
    if not foreign_claims:
        return ''
    preview = ', '.join(foreign_claims[:OVERLAP_PREVIEW_LIMIT])
    if len(foreign_claims) > OVERLAP_PREVIEW_LIMIT:
        preview = '{0}, ...'.format(preview)
    return (
        'Unsafe shared-worktree branch switch {0} -> {1} while foreign active claims exist: {2}. '
        'Use branch_strategy=none or isolated worktrees.'
    ).format(current_branch, target_branch, preview)


def _push_cooldown_reason(
    *,
    events: List[Dict[str, Any]],
    task_id: str,
    agent_id: str,
    cooldown_seconds: int,
) -> str:
    if cooldown_seconds <= 0:
        return ''
    latest = _latest_push_event(events)
    if not latest:
        return ''
    if latest.get('task_id') == task_id or latest.get('agent') == agent_id:
        return ''
    latest_ts = parse_ts(str(latest.get('ts') or ''))
    if not latest_ts:
        return ''
    elapsed = int(max(0.0, (datetime.now(timezone.utc) - latest_ts).total_seconds()))
    if elapsed >= cooldown_seconds:
        return ''
    remaining = cooldown_seconds - elapsed
    return 'cooldown {0}s remaining after push by {1}/{2}'.format(
        remaining,
        latest.get('task_id') or 'unknown-task',
        latest.get('agent') or 'unknown-agent',
    )


def _latest_push_event(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    latest: Dict[str, Any] = {}
    latest_ts: Optional[datetime] = None
    for event in events:
        event_type = str(_event_field(event, 'type') or '').strip()
        task_id = str(_event_field(event, 'task_id') or '').strip()
        if not task_id:
            continue
        is_push = event_type == 'push'
        if not is_push and event_type == 'note':
            message = str(_event_field(event, 'message') or '').strip().lower()
            is_push = message.startswith('push ')
        if not is_push:
            continue
        event_ts = parse_ts(str(event.get('ts') or ''))
        if not event_ts:
            continue
        if latest_ts is not None and event_ts <= latest_ts:
            continue
        latest_ts = event_ts
        latest = {
            'task_id': task_id,
            'agent': event.get('agent') or '',
            'ts': event.get('ts') or '',
        }
    return latest


def _event_field(event: Dict[str, Any], key: str) -> Any:
    payload = event.get('payload')
    if isinstance(payload, dict) and key in payload:
        return payload[key]
    return event.get(key)
