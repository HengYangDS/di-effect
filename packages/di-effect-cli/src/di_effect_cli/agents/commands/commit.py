"""ACP-2 git commit command handler.

Responsibility: Apply ACP-2 git commit policy and emit commit plans or commits.
Usage: Call run_commit() from CLI wiring to enforce commit guardrails.
Boundary: Delegates git operations to ACP-2 git helpers; no CLI registration.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
import subprocess
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.agents.core.config import load_git_config
from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.constants import OVERLAP_PREVIEW_LIMIT
from di_effect_cli.agents.git.branches import git_checkout_branch
from di_effect_cli.agents.git.branches import git_current_branch
from di_effect_cli.agents.git.branches import normalize_branch_name
from di_effect_cli.agents.git.diff import git_count_file_lines
from di_effect_cli.agents.git.diff import git_diff_numstat
from di_effect_cli.agents.git.run import git_run
from di_effect_cli.agents.git.status import git_has_staged_changes
from di_effect_cli.agents.git.status import git_status_entries
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import validate_task_id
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
from di_effect_cli.output import emit_line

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
    """Execute the ACP-2 commit workflow.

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

    tasks, _ = build_state(load_events())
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
        'scope': scope,
        'agent_id': agent_id,
        'status': status,
        'priority': priority,
    }
    safe_values = {key: _safe_format_value(value) for key, value in values.items()}

    template = args.message_template or config.get('commit_message_template') or '{task_id}'
    if args.message:
        subject_raw = args.message
    else:
        try:
            subject_raw = template.format_map(safe_values)
        except KeyError as exc:
            return quiet_fail('Commit template missing key: {0}'.format(exc))
    subject_raw = subject_raw.strip()
    if not subject_raw:
        return quiet_fail('Commit message cannot be empty.')
    subject_lines = subject_raw.splitlines()
    subject = subject_lines[0].strip()
    body_lines: List[str] = []
    if len(subject_lines) > 1:
        extra_body = '\n'.join(line.rstrip() for line in subject_lines[1:]).strip()
        if extra_body:
            body_lines.append(extra_body)

    footers: List[str] = []
    for footer in config.get('footers') or []:
        if not footer:
            continue
        try:
            formatted = footer.format_map(safe_values).strip()
        except KeyError as exc:
            return quiet_fail('Commit footer missing key: {0}'.format(exc))
        if formatted:
            footers.append(formatted)
    if footers:
        body_lines.extend(footers)
    body = '\n'.join(body_lines).strip()

    def build_plan() -> Tuple[Optional[Dict[str, Any]], Optional[str]]:  # noqa: C901, PLR0912, PLR0915
        """Build a commit plan from git status and config.

        Returns:
            Tuple[Optional[Dict[str, Any]], Optional[str]]: Plan payload and error message.
        """
        if task is None:
            return None, 'Task context missing.'
        entries = git_status_entries()
        if not entries:
            return None, 'No git changes to commit.'
        entry_map: Dict[str, Dict[str, Any]] = {}
        changed_paths: List[str] = []
        for entry in entries:
            path = entry.get('path')
            if not path:
                continue
            entry_map[path] = entry
            changed_paths.append(path)
        task_files = task_data.get('files') or []
        candidates: List[str] = []
        if task_files:
            task_file_set = set(task_files)
            for entry in entries:
                path = entry.get('path')
                if not path:
                    continue
                if path in task_file_set or entry.get('rename_from') in task_file_set:
                    candidates.append(path)
        else:
            candidates = list(changed_paths)
        candidates = [item for item in candidates if item]
        candidates = list(dict.fromkeys(candidates))
        auto_include_unrelated = bool(config.get('auto_include_unrelated'))
        auto_include_untracked = bool(config.get('auto_include_untracked'))
        if not candidates:
            return None, 'No matching git changes for task files. Sync task files first.'
        untracked = [entry['path'] for entry in entries if entry.get('untracked')]
        if untracked:
            if auto_include_untracked:
                candidates.extend(untracked)
                candidates = list(dict.fromkeys(candidates))
            elif not config.get('allow_untracked'):
                preview = ', '.join(sorted(untracked)[:OVERLAP_PREVIEW_LIMIT])
                return (
                    None,
                    'Untracked files present: {0}. Add them or enable allow_untracked.'.format(
                        preview
                    ),
                )
        if config.get('require_clean'):
            allowed = set(candidates)
            outside: List[str] = []
            for entry in entries:
                path = entry.get('path')
                if not path or path in allowed:
                    continue
                if entry.get('untracked') and (
                    config.get('allow_untracked') or auto_include_untracked
                ):
                    continue
                outside.append(path)
            if outside:
                if auto_include_unrelated:
                    candidates.extend(outside)
                    candidates = list(dict.fromkeys(candidates))
                else:
                    preview = ', '.join(sorted(outside)[:OVERLAP_PREVIEW_LIMIT])
                    return None, 'Unrelated git changes present: {0}.'.format(preview)
        max_files = int(config.get('max_files') or 0)
        if max_files and len(candidates) > max_files:
            return (
                None,
                'Too many files to commit ({0} > {1}).'.format(len(candidates), max_files),
            )
        max_lines = int(config.get('max_lines') or 0)
        total_lines = 0
        if max_lines:
            stats = git_diff_numstat(candidates)
            for path in candidates:
                entry = entry_map.get(path) or {}
                if entry.get('untracked'):
                    total_lines += git_count_file_lines(get_paths().root / path)
                    continue
                added, deleted = stats.get(path, (0, 0))
                if added is None or deleted is None:
                    total_lines = max_lines + 1
                    break
                total_lines += int(added) + int(deleted)
            if total_lines > max_lines:
                return (
                    None,
                    'Too many lines changed ({0} > {1}).'.format(total_lines, max_lines),
                )
        return {
            'entries': entries,
            'entry_map': entry_map,
            'candidates': candidates,
            'total_lines': total_lines,
        }, None

    def _chunk_git_add(candidates: List[str]) -> List[List[str]]:
        batches: List[List[str]] = []
        batch: List[str] = []
        size = 0
        max_items = 150
        max_chars = 8000
        for path in candidates:
            path_len = len(path) + 1
            if batch and (len(batch) >= max_items or size + path_len > max_chars):
                batches.append(batch)
                batch = []
                size = 0
            batch.append(path)
            size += path_len
        if batch:
            batches.append(batch)
        return batches

    def _run_git_add(candidates: List[str]) -> Tuple[bool, str]:
        result = git_run(['add', '--', *candidates])
        if result and result.returncode == 0:
            return True, ''
        stderr = result.stderr.strip() if result else ''
        if not candidates:
            return False, stderr or 'git add failed'
        for batch in _chunk_git_add(candidates):
            batch_result = git_run(['add', '--', *batch])
            if not batch_result or batch_result.returncode != 0:
                batch_err = batch_result.stderr.strip() if batch_result else ''
                return False, batch_err or stderr or 'git add failed'
        return True, ''

    with FileLock(get_paths().git_lock_file):
        if config.get('require_index_clean') and git_has_staged_changes():
            return quiet_fail('Staged changes present; commit or reset the index first.')
        plan, error_message = build_plan()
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
                result = subprocess.run(  # noqa: S603 - commands are explicitly configured
                    command_args,
                    cwd=str(get_paths().root),
                    check=False,
                )
                if result.returncode != 0:
                    return quiet_fail('Pre-commit command failed: {0}'.format(command))
            plan, error_message = build_plan()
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
            if current_branch != branch_name and not git_checkout_branch(branch_name):
                return quiet_fail('Failed to switch to branch {0}.'.format(branch_name))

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
                        'push': bool(config.get('push')),
                    }
                )
                emit_json(payload, json_lines=args.json_lines)
                return 0
            if not args.quiet:
                emit_line('Commit plan for task {0}'.format(task_id))
                emit_line('- files: {0}'.format(', '.join(plan_data['candidates'])))
                emit_line('- lines: {0}'.format(plan_data['total_lines']))
                if branch_name:
                    emit_line('- branch: {0}'.format(branch_name))
                emit_line('- message: {0}'.format(subject))
                if body:
                    emit_line('- body: {0}'.format(body.replace('\\n', '; ')))
                emit_line('- push: {0}'.format('yes' if config.get('push') else 'no'))
            return 0

        added, add_error = _run_git_add(plan_data['candidates'])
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
        if config.get('push'):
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
                    'remote': config.get('remote') or 'origin',
                }
            )
            emit_json(payload, json_lines=args.json_lines)
        return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _safe_format_value(value: object) -> str:
    """Escape format braces in user-provided values.

    Args:
        value (object): Value to format safely.

    Returns:
        str: Escaped string value.
    """
    text = str(value)
    return text.replace('{', '{{').replace('}', '}}')

