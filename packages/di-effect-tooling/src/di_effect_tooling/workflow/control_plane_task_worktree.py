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

from di_effect_cli.agents.core.config import load_score_config
from di_effect_cli.agents.state.claims import load_claims as load_agent_claims
from di_effect_cli.agents.state.events import load_events as load_agent_events
from di_effect_cli.agents.state.score import select_candidate as select_agent_candidate
from di_effect_cli.agents.state.tasks import build_state as build_agent_state
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.task_worktree import ensure_task_worktree
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name
from di_effect_tooling.workflow.runtime_provider import runtime_provider_capabilities

# ============================================================================
# Private Helpers
# ============================================================================


def _runtime_capabilities(runtime_provider: str) -> Dict[str, object]:
    """Return runtime capability payload."""
    return runtime_provider_capabilities(runtime_provider)


def _maybe_bootstrap_task(
    args: SimpleNamespace,
    *,
    root: Path,
    env: Dict[str, str],
    evidence: EvidenceSession,
    runtime_provider: str,
) -> Optional[str]:
    """Create a task from git changes when no task is available."""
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
    """Return the execution root, auto-materializing one task worktree when required."""
    if runtime_provider != 'control_plane':
        return root
    status = evaluate_primary_worktree_branch(root, current_root=root)
    if not status.primary_is_current:
        return root
    task_id = (
        _maybe_bootstrap_task(
            args,
            root=root,
            env=env,
            evidence=evidence,
            runtime_provider=runtime_provider,
        )
        or _select_control_plane_task_id()
    )
    if not task_id:
        raise RuntimeError(
            'Primary checkout execution requires an eligible control-plane task so a linked task '
            'worktree can be materialized before automation runs.'
        )
    task_branch = _resolve_control_plane_task_branch(task_id)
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


def _select_control_plane_task_id() -> Optional[str]:
    """Return the best current control-plane task candidate, if any."""
    tasks, _ = build_agent_state(load_agent_events())
    if not tasks:
        return None
    candidate = select_agent_candidate(
        tasks,
        load_agent_claims(),
        include_stale=False,
        avoid_overlap=True,
        score_config=load_score_config(''),
    )
    if not isinstance(candidate, dict):
        return None
    task_id = str(candidate.get('task_id') or '').strip()
    return task_id or None


def _resolve_control_plane_task_branch(task_id: str) -> str:
    """Resolve the canonical task branch for one control-plane task."""
    tasks, _ = build_agent_state(load_agent_events())
    task = tasks.get(task_id) or {}
    token = str(task.get('task_branch') or task_id).strip() or task_id
    return normalize_task_branch_name(token)


def _build_agents_command(*parts: str) -> List[str]:
    """Build runtime command (control_plane implementation)."""
    return [sys.executable, '-m', 'di_effect_cli.agents.cli', *parts]


def _has_any_tasks(*, root: Path, env: Dict[str, str], runtime_provider: str) -> bool:
    """Return whether runtime provider currently has at least one task."""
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
    """Return whether git working tree has changes."""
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
    """Return utc stamp."""
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


def _safe_id(value: str) -> str:
    """Return safe ID."""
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
