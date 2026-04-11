"""Control-plane task-worktree workflow helpers.

Responsibility: Resolve task-scoped execution roots for control-plane automation.
Usage: Import these private helpers into workflow entrypoints that need claim/task bootstrap logic.
Boundary: Uses control-plane commands and worktree helpers; no CLI registration or step execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.control_plane_runtime import resolve_agents_runtime_dir
from di_effect_tooling.repo.task_worktree import ensure_task_worktree
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name
from di_effect_tooling.workflow.runtime_provider import runtime_provider_capabilities

# ============================================================================
# Private Helpers
# ============================================================================


def _runtime_capabilities(runtime_provider: str) -> Dict[str, object]:
    """Return runtime capability metadata for one provider.

    Args:
        runtime_provider (str): Runtime provider token to inspect.

    Returns:
        Dict[str, object]: Capability payload for the runtime provider.
    """
    return runtime_provider_capabilities(runtime_provider)


def _maybe_bootstrap_task(
    args: SimpleNamespace,
    *,
    root: Path,
    env: Dict[str, str],
    evidence: EvidenceSession,
    runtime_provider: str,
) -> Optional[str]:
    """Create one control-plane task from git changes when needed.

    Args:
        args (SimpleNamespace): Parsed workflow arguments.
        root (Path): Primary checkout root used for command execution.
        env (Dict[str, str]): Process environment for spawned commands.
        evidence (EvidenceSession): Evidence sink for operator-visible notes.
        runtime_provider (str): Runtime provider token for capability checks.

    Returns:
        Optional[str]: Bootstrapped task id when one task is created, otherwise ``None``.
    """
    runtime_caps = _runtime_capabilities(runtime_provider)
    if not bool(runtime_caps.get('task_bootstrap_supported')):
        evidence.emit(
            'Task bootstrap is skipped for runtime provider `{0}` (no task bootstrap adapter yet).'.format(
                runtime_provider
            )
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

    task_id = _safe_id('{0}-{1}'.format(args.bootstrap_task_prefix, _utc_stamp()))
    command = _build_agents_command(
        'task',
        'add',
        task_id,
        args.bootstrap_task_title,
        '--status',
        'now',
        '--scope',
        args.bootstrap_scope,
        '--goal',
        'Complete {0} work safely and verifiably.'.format(args.bootstrap_scope),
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
    if result.returncode != 0:
        evidence.emit('Failed to bootstrap task from git changes.')
        if result.stdout:
            evidence.emit(result.stdout.strip())
        if result.stderr:
            evidence.emit(result.stderr.strip())
        return None
    if evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='no runtime task candidate available',
            decision='bootstrap task from git status changes',
            alternatives=['manual task creation', 'run without claim'],
            reason='keeps automation loop productive in single-agent sessions',
        )
    evidence.emit('Bootstrapped runtime task ({0}): {1}'.format(runtime_provider, task_id))
    return task_id


def _resolve_runtime_execution_root(
    args: SimpleNamespace,
    *,
    root: Path,
    env: Dict[str, str],
    evidence: EvidenceSession,
    runtime_provider: str,
) -> Path:
    """Return the runtime execution root for one workflow run.

    Args:
        args (SimpleNamespace): Parsed workflow arguments.
        root (Path): Current checkout root.
        env (Dict[str, str]): Process environment for spawned commands.
        evidence (EvidenceSession): Evidence sink for operator-visible notes.
        runtime_provider (str): Runtime provider token for the workflow run.

    Returns:
        Path: Execution root that the workflow should run under.

    Raises:
        RuntimeError: Raised when the primary checkout needs a task worktree but
            no eligible control-plane task is available.
    """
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
            'Created linked task worktree for {0}: {1}'.format(
                task_id,
                bootstrap.worktree_path.as_posix(),
            )
        )
    elif bootstrap.reused_existing:
        evidence.emit(
            'Reusing linked task worktree for {0}: {1}'.format(
                task_id,
                bootstrap.worktree_path.as_posix(),
            )
        )
    return bootstrap.worktree_path


def _select_control_plane_task_id(*, root: Path, env: Dict[str, str]) -> Optional[str]:
    """Return the current best control-plane task candidate.

    Args:
        root (Path): Checkout root used to run the focus command.
        env (Dict[str, str]): Process environment for spawned commands.

    Returns:
        Optional[str]: Selected task id when focus emits one, otherwise ``None``.
    """
    result = run_command(
        _build_agents_command('focus', '--json-lines'),
        cwd=root,
        env=env,
        capture_output=True,
    )
    if result.returncode != 0:
        return None
    for line in reversed([item.strip() for item in result.stdout.splitlines() if item.strip()]):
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
    """Resolve the canonical branch name for one control-plane task.

    Args:
        task_id (str): Control-plane task identifier.
        root (Path): Checkout root used to resolve shared runtime state.
        env (Dict[str, str]): Process environment carrying optional ``AGENTS_DIR``.

    Returns:
        str: Canonical ``task/*`` branch for the task.
    """
    token = _find_task_branch(task_id, root=root, env=env) or task_id
    return normalize_task_branch_name(token)


def _build_agents_command(*parts: str) -> List[str]:
    """Build one control-plane CLI module command.

    Args:
        *parts (str): Additional CLI arguments appended after the module path.

    Returns:
        List[str]: Python command line for ``di_effect_cli.agents.cli``.
    """
    return [sys.executable, '-m', 'di_effect_cli.agents.cli', *parts]


def _find_task_branch(
    task_id: str,
    *,
    root: Path,
    env: Dict[str, str],
) -> str:
    """Return the latest task-branch token recorded for one task.

    Args:
        task_id (str): Control-plane task identifier.
        root (Path): Checkout root used to resolve shared runtime state.
        env (Dict[str, str]): Process environment carrying optional ``AGENTS_DIR``.

    Returns:
        str: Most recent recorded task-branch token, or an empty string.
    """
    latest = ''
    for event in _load_control_plane_events(root=root, env=env):
        if _event_task_id(event) != task_id:
            continue
        token = _event_task_branch(event)
        if token:
            latest = token
    return latest


def _load_control_plane_events(*, root: Path, env: Dict[str, str]) -> List[Dict[str, object]]:
    """Load control-plane events from the shared runtime log.

    Args:
        root (Path): Checkout root used to resolve shared runtime state.
        env (Dict[str, str]): Process environment carrying optional ``AGENTS_DIR``.

    Returns:
        List[Dict[str, object]]: Parsed JSON event payloads from the shared log.
    """
    events_file = _control_plane_events_file(root=root, env=env)
    if not events_file.exists():
        return []
    events: List[Dict[str, object]] = []
    for raw in events_file.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except ValueError:
            continue
        if isinstance(payload, dict):
            events.append(payload)
    return events


def _control_plane_events_file(*, root: Path, env: Dict[str, str]) -> Path:
    """Return the shared control-plane events log path.

    Args:
        root (Path): Checkout root used to resolve the default agents directory.
        env (Dict[str, str]): Process environment carrying optional ``AGENTS_DIR``.

    Returns:
        Path: Resolved path to the shared ``events.log`` file.
    """
    return resolve_agents_runtime_dir(root, current_root=root, env=env) / 'events.log'


def _event_task_id(event: Dict[str, object]) -> str:
    """Return the task id carried by one event, if any.

    Args:
        event (Dict[str, object]): Event payload from the shared runtime log.

    Returns:
        str: Extracted task id, or an empty string when none is present.
    """
    payload_dict = _payload_object_dict(event.get('payload'))
    return str(event.get('task_id') or payload_dict.get('task_id') or '').strip()


def _event_task_branch(event: Dict[str, object]) -> str:
    """Return the task branch carried by one event, if any.

    Args:
        event (Dict[str, object]): Event payload from the shared runtime log.

    Returns:
        str: Extracted task-branch token, or an empty string when none is present.
    """
    payload_dict = _payload_object_dict(event.get('payload'))
    return str(payload_dict.get('task_branch') or event.get('task_branch') or '').strip()


def _payload_object_dict(payload: object) -> Dict[str, object]:
    """Return one string-keyed event payload dictionary.

    Args:
        payload (object): Candidate event payload.

    Returns:
        Dict[str, object]: Dictionary with string keys when the payload is a mapping, otherwise
            an empty dictionary.
    """
    if not isinstance(payload, dict):
        return {}
    normalized: Dict[str, object] = {}
    for key, value in payload.items():
        normalized[str(key)] = value
    return normalized


def _has_any_tasks(*, root: Path, env: Dict[str, str], runtime_provider: str) -> bool:
    """Return whether the runtime provider currently has at least one task.

    Args:
        root (Path): Checkout root used to run the doctor command.
        env (Dict[str, str]): Process environment for spawned commands.
        runtime_provider (str): Runtime provider token to inspect.

    Returns:
        bool: ``True`` when the control-plane runtime reports at least one task.
    """
    runtime_caps = _runtime_capabilities(runtime_provider)
    if not bool(runtime_caps.get('execution_supported')):
        return False
    if runtime_provider != 'control_plane':
        return False
    result = run_command(
        _build_agents_command('doctor', '--json-lines'),
        cwd=root,
        env=env,
        capture_output=True,
    )
    if result.returncode != 0:
        return False
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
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
    """Return whether the git working tree currently has changes.

    Args:
        root (Path): Checkout root used to run ``git status``.
        env (Dict[str, str]): Process environment for spawned commands.

    Returns:
        bool: ``True`` when the working tree is dirty.
    """
    result = run_command(
        ['git', 'status', '--porcelain'],
        cwd=root,
        env=env,
        capture_output=True,
    )
    if result.returncode != 0:
        return False
    return bool(result.stdout.strip())


def _utc_stamp() -> str:
    """Return the current UTC timestamp token.

    Returns:
        str: UTC timestamp in ``YYYYMMDD_HHMMSS`` format.
    """
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


def _safe_id(value: str) -> str:
    """Return a shell-safe task identifier token.

    Args:
        value (str): Raw candidate identifier.

    Returns:
        str: Sanitized identifier containing only alphanumeric, ``-``, and ``_``.
    """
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
