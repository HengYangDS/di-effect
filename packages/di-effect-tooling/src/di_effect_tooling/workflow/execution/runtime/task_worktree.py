"""Control-plane task-worktree workflow helpers.

Responsibility: Resolve task-scoped execution roots for control-plane automation.
Usage: Import these private helpers into workflow entrypoints that need claim/task bootstrap logic.
Boundary: Uses control-plane commands and worktree helpers; no CLI registration or step execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_contracts.repo.events.rows import event_task_id
from di_effect_contracts.repo.events.rows import event_text
from di_effect_stdlib.runtime.time import utc_now_token
from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.process.commands.argv import build_control_plane_cli_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.chronicle.loading import load_transition_chronicle_rows
from di_effect_tooling.repo.chronicle.resolution import resolve_shared_chronicle_file
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.task_worktree.bootstrap.control import ensure_task_worktree
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch
from di_effect_tooling.workflow.execution.runtime.provider import runtime_provider_capabilities

# ============================================================================
# Private Helpers
# ============================================================================


def _maybe_bootstrap_task(
    args: RuntimeNamespace,
    *,
    root: Path,
    env: Dict[str, str],
    evidence: EvidenceSession,
    runtime_provider: str,
) -> Optional[str]:
    runtime_caps = runtime_provider_capabilities(runtime_provider)
    if not bool(runtime_caps.get('task_bootstrap_supported')):
        evidence.emit(
            f'Task bootstrap is skipped for runtime provider `{runtime_provider}` (no task bootstrap adapter yet).'
        )
        return None
    if _has_any_tasks(root=root, env=env, runtime_provider=runtime_provider):
        return None
    if not args.bootstrap_task_from_git:
        evidence.emit('No task candidate available and bootstrap is disabled.')
        return None
    if not _git_has_changes(root=root, env=env):
        evidence.emit('No task candidate available and git working tree is clean.')
        return None

    task_id = _safe_id(f'{args.bootstrap_task_prefix}-{_utc_stamp()}')
    command = build_control_plane_cli_command(
        'task',
        'add',
        task_id,
        args.bootstrap_task_title,
        '--status',
        'now',
        '--scope',
        args.bootstrap_scope,
        '--goal',
        f'Complete {args.bootstrap_scope} work safely and verifiably.',
        '--acceptance',
        'Autopilot loop completes without required-step failures.',
        '--acceptance',
        'Policy and tests and docs checks pass for scoped changes.',
        '--risk-budget',
        'medium',
        '--responsible-agent-id',
        str(env.get('AGENT_ID') or 'agent-local'),
        '--type',
        args.bootstrap_type,
        '--priority',
        str(args.bootstrap_priority),
        '--files-from-git',
    )
    result = run_command(command, cwd=root, env=env, capture_output=True)
    if command_exit_code(result) != 0:
        evidence.emit('Failed to bootstrap task from git changes.')
        stdout = command_stdout(result).strip()
        stderr = command_stderr(result).strip()
        if stdout:
            evidence.emit(stdout)
        if stderr:
            evidence.emit(stderr)
        return None
    if evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='no runtime task candidate available',
            decision='bootstrap task from git status changes',
            alternatives=['manual task creation', 'run without claim'],
            reason='keeps automation loop productive in single-agent sessions',
        )
    evidence.emit(f'Bootstrapped runtime task ({runtime_provider}): {task_id}')
    return task_id


def _resolve_runtime_execution_root(
    args: RuntimeNamespace,
    *,
    root: Path,
    env: Dict[str, str],
    evidence: EvidenceSession,
    runtime_provider: str,
) -> Path:
    """Return the runtime execution root for one workflow run."""
    if runtime_provider != 'control_plane':
        return root
    status = evaluate_primary_worktree_branch(root, current_root=root)
    if not status.primary_is_current:
        return root
    task_id = _maybe_bootstrap_task(
        args,
        root=root,
        env=env,
        evidence=evidence,
        runtime_provider=runtime_provider,
    ) or _select_control_plane_task_id(root=root, env=env)
    if not task_id:
        raise RuntimeError(
            'Primary checkout execution requires an eligible control-plane task so a linked task '
            'worktree can be materialized before automation runs.'
        )
    task_branch = _resolve_control_plane_task_branch(task_id, root=root, env=env)
    bootstrap = ensure_task_worktree(
        root,
        branch_name=task_branch,
        current_root=root,
    )
    if bootstrap.created:
        evidence.emit(
            f'Created linked task worktree for {task_id}: {bootstrap.worktree_path.as_posix()}'
        )
    elif bootstrap.reused_existing:
        evidence.emit(
            f'Reusing linked task worktree for {task_id}: {bootstrap.worktree_path.as_posix()}'
        )
    _initialize_control_plane_runtime(root=bootstrap.worktree_path, env=env, evidence=evidence)
    return bootstrap.worktree_path


def _select_control_plane_task_id(*, root: Path, env: Dict[str, str]) -> Optional[str]:
    result = run_command(
        build_control_plane_cli_command('focus', '--json-lines'),
        cwd=root,
        env=env,
        capture_output=True,
    )
    if command_exit_code(result) != 0:
        return None
    for line in reversed(
        [item.strip() for item in command_stdout(result).splitlines() if item.strip()]
    ):
        try:
            payload = json.loads(line)
        except ValueError:
            continue
        if not isinstance(payload, dict):
            continue
        task_id = str(payload.get('task_id') or '').strip()
        if task_id:
            return task_id
    return None


def _resolve_control_plane_task_branch(
    task_id: str,
    *,
    root: Path,
    env: Dict[str, str],
) -> str:
    token = _find_task_branch(task_id, root=root, env=env) or task_id
    return normalize_task_branch_name(token)


def _initialize_control_plane_runtime(
    *, root: Path, env: Dict[str, str], evidence: EvidenceSession
) -> None:
    result = run_command(
        build_control_plane_cli_command('init'), cwd=root, env=env, capture_output=True
    )
    if command_exit_code(result) == 0:
        return
    evidence.emit('Control-plane runtime initialization failed.')
    stdout = command_stdout(result).strip()
    stderr = command_stderr(result).strip()
    if stdout:
        evidence.emit(stdout)
    if stderr:
        evidence.emit(stderr)


def _find_task_branch(
    task_id: str,
    *,
    root: Path,
    env: Dict[str, str],
) -> str:
    latest = ''
    for event in _load_control_plane_events(root=root, env=env):
        if event_task_id(event) != task_id:
            continue
        token = event_text(event, 'task_branch').strip()
        if token:
            latest = token
    return latest


def _load_control_plane_events(*, root: Path, env: Dict[str, str]) -> List[Dict[str, object]]:
    _ = env
    chronicle_file = resolve_shared_chronicle_file(root)
    return load_transition_chronicle_rows(chronicle_file)


def _has_any_tasks(*, root: Path, env: Dict[str, str], runtime_provider: str) -> bool:
    runtime_caps = runtime_provider_capabilities(runtime_provider)
    if not bool(runtime_caps.get('execution_supported')):
        return False
    if runtime_provider != 'control_plane':
        return False
    result = run_command(
        build_control_plane_cli_command('doctor', '--json-lines'),
        cwd=root,
        env=env,
        capture_output=True,
    )
    if command_exit_code(result) != 0:
        return False
    lines = [line.strip() for line in command_stdout(result).splitlines() if line.strip()]
    if not lines:
        return False
    try:
        payload = json.loads(lines[-1])
    except ValueError:
        return False
    summary = payload.get('summary')
    if not isinstance(summary, dict):
        return False
    total = summary.get('total', 0)
    if not isinstance(total, int):
        return False
    return total > 0


def _git_has_changes(*, root: Path, env: Dict[str, str]) -> bool:
    result = run_command(
        ['git', 'status', '--porcelain'],
        cwd=root,
        env=env,
        capture_output=True,
    )
    if command_exit_code(result) != 0:
        return False
    return bool(command_stdout(result).strip())


def _utc_stamp() -> str:
    return utc_now_token(separator='_', suffix='')


def _safe_id(value: str) -> str:
    if not value:
        return 'agentic'
    cleaned = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            cleaned.append(ch)
        else:
            cleaned.append('_')
    candidate = ''.join(cleaned).strip('_')
    return candidate or 'agentic'
