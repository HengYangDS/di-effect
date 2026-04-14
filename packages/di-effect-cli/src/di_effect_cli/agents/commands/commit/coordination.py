"""Control-plane commit coordination guards.

Responsibility: Enforce task-branch, worktree, and push-cooldown coordination before commits.
Usage: Import from the commit command orchestrator before branch switching or pushing.
Boundary: Reads control-plane and git metadata only; no commit or push side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.core.constants import OVERLAP_PREVIEW_LIMIT
from di_effect_cli.agents.core.time import parse_ts
from di_effect_cli.agents.core.worktree import same_worktree_root
from di_effect_cli.agents.io.paths import get_paths
from di_effect_contracts.repo.event_rows import event_text
from di_effect_tooling.repo.worktree_runtime import build_default_task_worktree_path
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import normalize_agent_branch_name
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'expected_task_branch',
    'agent_task_branch',
    'push_cooldown_reason',
    'shared_worktree_branch_switch_error',
    'task_worktree_coordination_error',
]

# ============================================================================
# Public API
# ============================================================================


def expected_task_branch(
    task_id: str, task_data: Dict[str, Any], *, agent_id: str = '', strategy: str = 'task'
) -> str:
    """Return the canonical task branch for one task payload.

    Args:
        task_id (str): Task identifier.
        task_data (Dict[str, Any]): Stored task payload.
        agent_id (str): Optional agent identifier for agent-based strategy.
        strategy (str): Branch strategy (task or agent).

    Returns:
        str: Canonical branch token.
    """
    if strategy == 'agent' and agent_id:
        return agent_task_branch(agent_id, task_id)
    token = str(task_data.get('task_branch') or task_id or '').strip()
    return normalize_task_branch_name(token)


def agent_task_branch(agent_id: str, task_id: str) -> str:
    """Return the canonical agent-task branch.

    Args:
        agent_id (str): Agent identifier.
        task_id (str): Task identifier.

    Returns:
        str: Canonical ``agent/*`` branch token.
    """
    return normalize_agent_branch_name(agent_id, task_id)


def task_worktree_coordination_error(
    *,
    task_id: str,
    task_data: Dict[str, Any],
    claim: Optional[Dict[str, Any]],
    current_branch: Optional[str],
    target_branch: Optional[str],
    current_root: Optional[Any] = None,
) -> str:
    """Validate that commit execution stays inside the correct task worktree.

    Args:
        task_id (str): Task identifier.
        task_data (Dict[str, Any]): Stored task payload.
        claim (Optional[Dict[str, Any]]): Active claim payload, if present.
        current_branch (Optional[str]): Branch currently checked out.
        target_branch (Optional[str]): Branch the commit flow intends to use.
        current_root (Optional[Any]): Explicit checkout root override for coordination checks.

    Returns:
        str: Validation error message, or an empty string when valid.
    """
    current_root_path = _resolve_checkout_root(current_root)
    resolved_task_branch = expected_task_branch(task_id, task_data)
    try:
        status = evaluate_primary_worktree_branch(current_root_path, current_root=current_root_path)
    except RuntimeError as exc:
        return str(exc)
    if not status.primary_matches_expected:
        if status.primary_is_dirty:
            return (
                'Primary checkout {0} drifted to {1} and is dirty. Repair the primary worktree '
                'manually before continuing.'
            ).format(
                status.primary_worktree.path.as_posix(),
                status.primary_worktree.branch or 'DETACHED',
            )
        return (
            'Primary checkout {0} drifted to {1}. Run '
            '`python -m scripts.checks.check_primary_worktree_branch --repair` before committing.'
        ).format(
            status.primary_worktree.path.as_posix(),
            status.primary_worktree.branch or 'DETACHED',
        )
    if claim:
        bound_root = str(claim.get('checkout_root') or '').strip()
        if bound_root and not same_worktree_root(bound_root, current_root_path):
            return (
                'Task {0} is claimed from checkout {1}, but commit is running from {2}. '
                'Re-claim from the intended worktree or release the old claim first.'
            ).format(
                task_id,
                bound_root,
                current_root_path.as_posix(),
            )
    target = str(target_branch or '').strip() or resolved_task_branch
    current = str(current_branch or '').strip()
    if target and current != target and status.primary_is_current:
        expected_root = (
            str((claim or {}).get('expected_checkout_root') or '').strip()
            or build_default_task_worktree_path(
                status.primary_worktree.path,
                resolved_task_branch,
            ).as_posix()
        )
        return (
            'Refusing to switch the primary checkout {0} from {1} to {2}. '
            'Create or use the canonical task worktree {3} for {4}.'
        ).format(
            status.primary_worktree.path.as_posix(),
            current or 'DETACHED',
            target,
            expected_root,
            resolved_task_branch,
        )
    if target_branch and target and current != target:
        return ''
    if target and current != target:
        return (
            'Current checkout branch {0} does not match task branch {1} for {2}. '
            'Switch the linked worktree manually or use the task branch strategy.'
        ).format(
            current or 'DETACHED',
            target,
            task_id,
        )
    return ''


def shared_worktree_branch_switch_error(
    *,
    agent_id: str,
    task_id: str,
    current_branch: Any,
    target_branch: str,
    claims: Dict[str, Dict[str, Any]],
    enabled: bool,
    current_root: Optional[Any] = None,
) -> str:
    """Reject branch switches inside a checkout shared by foreign active claims.

    Args:
        agent_id (str): Active agent id.
        task_id (str): Task being committed.
        current_branch (Any): Current branch token.
        target_branch (str): Target task branch token.
        claims (Dict[str, Dict[str, Any]]): Active claim table.
        enabled (bool): Whether the protection is active.
        current_root (Optional[Any]): Explicit checkout root override for coordination checks.

    Returns:
        str: Validation error message, or an empty string when safe.
    """
    if not enabled:
        return ''
    if not current_branch or current_branch == target_branch:
        return ''
    current_checkout_root = _resolve_checkout_root(current_root)
    foreign_claims = []
    for foreign_task_id in sorted(claims):
        claim = claims[foreign_task_id]
        if claim.get('stale'):
            continue
        if foreign_task_id == task_id:
            continue
        if claim.get('agent') == agent_id:
            continue
        claim_checkout_root = str(
            claim.get('checkout_root') or claim.get('worktree_root') or ''
        ).strip()
        if claim_checkout_root and not same_worktree_root(
            claim_checkout_root, current_checkout_root
        ):
            continue
        foreign_claims.append('{0}({1})'.format(foreign_task_id, claim.get('agent') or 'unknown'))
    if not foreign_claims:
        return ''
    preview = ', '.join(foreign_claims[:OVERLAP_PREVIEW_LIMIT])
    if len(foreign_claims) > OVERLAP_PREVIEW_LIMIT:
        preview = '{0}, ...'.format(preview)
    return (
        'Unsafe shared-worktree branch switch {0} -> {1} while foreign active claims exist: {2}. '
        'Use isolated task worktrees instead of switching shared branches.'
    ).format(current_branch, target_branch, preview)


def push_cooldown_reason(
    *,
    events: List[Dict[str, Any]],
    task_id: str,
    agent_id: str,
    cooldown_seconds: int,
) -> str:
    """Return the push deferral reason when a foreign recent push is still cooling down.

    Args:
        events (List[Dict[str, Any]]): Control-plane event stream.
        task_id (str): Current task id.
        agent_id (str): Current agent id.
        cooldown_seconds (int): Required cool-down window in seconds.

    Returns:
        str: Human-readable defer reason, or an empty string when push is allowed.
    """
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


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_checkout_root(current_root: Optional[Any]) -> Path:
    """Resolve the current checkout root for coordination helpers.

    Args:
        current_root (Optional[Any]): Explicit checkout root override.

    Returns:
        Path: Resolved checkout root path.
    """
    if current_root is None:
        return Path(str(get_paths().root)).resolve()
    return Path(str(current_root)).resolve()


def _latest_push_event(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    latest: Dict[str, Any] = {}
    latest_ts: Optional[datetime] = None
    for event in events:
        event_type = event_text(event, 'type').strip()
        task_id = event_text(event, 'task_id').strip()
        if not task_id:
            continue
        is_push = event_type == 'push'
        if not is_push and event_type == 'note':
            message = event_text(event, 'message').strip().lower()
            is_push = message.startswith('push ')
        if not is_push:
            continue
        event_ts = parse_ts(event_text(event, 'ts'))
        if not event_ts:
            continue
        if latest_ts is not None and event_ts <= latest_ts:
            continue
        latest_ts = event_ts
        latest = {
            'task_id': task_id,
            'agent': event_text(event, 'agent'),
            'ts': event_text(event, 'ts'),
        }
    return latest
