"""Control-plane commit coordination guards.

Responsibility: Enforce task-branch, worktree, and push-cooldown coordination before commits.
Usage: Import from the commit command orchestrator before branch switching or pushing.
Boundary: Reads control-plane and git metadata only; no commit or push side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.core.constants import OVERLAP_PREVIEW_LIMIT
from di_effect_cli.control_plane.core.time import parse_ts
from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_contracts.repo.events.rows import event_text
from di_effect_stdlib.runtime.time import utc_datetime
from di_effect_tooling.repo.control_plane.checkout import canonical_checkout_metadata
from di_effect_tooling.repo.control_plane.checkout import same_worktree_root
from di_effect_tooling.repo.task_worktree.branches.identity import build_default_task_worktree_path
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch

# ============================================================================
# Public API
# ============================================================================


def expected_task_branch(task_id: str, task_data: Dict[str, object]) -> str:
    """Return the canonical task branch for one task payload."""
    token = str(task_data.get('task_branch') or task_id or '').strip()
    return normalize_task_branch_name(token)


def task_worktree_coordination_error(
    *,
    task_id: str,
    task_data: Dict[str, object],
    lease: Optional[Dict[str, object]],
    current_branch: Optional[str],
    target_branch: Optional[str],
    current_root: Optional[object] = None,
) -> str:
    """Validate that commit execution stays inside the correct task worktree."""
    current_root_path = _resolve_checkout_root(current_root)
    session_conflict = checkout_single_writer_error(current_root_path)
    if session_conflict:
        return session_conflict
    resolved_task_branch = expected_task_branch(task_id, task_data)
    try:
        status = evaluate_primary_worktree_branch(current_root_path, current_root=current_root_path)
    except RuntimeError as exc:
        return str(exc)
    primary_error = _primary_worktree_state_error(status)
    if primary_error:
        return primary_error
    if lease:
        bound_root = canonical_checkout_metadata(lease).get('checkout_root', '')
        if bound_root and not same_worktree_root(bound_root, current_root_path):
            return (
                f'Task {task_id} is leased from checkout {bound_root}, but commit is running from {current_root_path.as_posix()}. '
                'Re-acquire the lease from the intended worktree or release the old lease first.'
            )
    target = str(target_branch or '').strip() or resolved_task_branch
    current = str(current_branch or '').strip()
    if target and current != target and status.primary_is_current:
        expected_root = (
            str((lease or {}).get('expected_checkout_root') or '').strip()
            or build_default_task_worktree_path(
                status.primary_worktree.path,
                resolved_task_branch,
            ).as_posix()
        )
        return (
            'Refusing to switch the primary checkout {} from {} to {}. '
            'Create or use the canonical task worktree {} for {}.'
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
            'Current checkout branch {} does not match task branch {} for {}. '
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
    current_branch: object,
    target_branch: str,
    leases: Dict[str, Dict[str, object]],
    enabled: bool,
    current_root: Optional[object] = None,
) -> str:
    """Reject branch switches inside a checkout shared by foreign active leases."""
    if not enabled:
        return ''
    if not current_branch or current_branch == target_branch:
        return ''
    current_checkout_root = _resolve_checkout_root(current_root)
    foreign_leases = []
    for foreign_task_id in sorted(leases):
        lease = leases[foreign_task_id]
        if lease.get('stale'):
            continue
        if foreign_task_id == task_id:
            continue
        if lease.get('agent') == agent_id:
            continue
        lease_checkout_root = canonical_checkout_metadata(lease).get('checkout_root', '')
        if lease_checkout_root and not same_worktree_root(
            lease_checkout_root, current_checkout_root
        ):
            continue
        foreign_leases.append('{}({})'.format(foreign_task_id, lease.get('agent') or 'unknown'))
    if not foreign_leases:
        return ''
    preview = ', '.join(foreign_leases[:OVERLAP_PREVIEW_LIMIT])
    if len(foreign_leases) > OVERLAP_PREVIEW_LIMIT:
        preview = f'{preview}, ...'
    return (
        f'Unsafe shared-worktree branch switch {current_branch} -> {target_branch} while foreign active leases exist: {preview}. '
        'Use isolated task worktrees instead of switching shared branches.'
    )


def push_cooldown_reason(
    *,
    events: List[Dict[str, object]],
    task_id: str,
    agent_id: str,
    cooldown_seconds: int,
) -> str:
    """Return the push deferral reason when a foreign recent push is still cooling down."""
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
    elapsed = int(max(0.0, (utc_datetime() - latest_ts).total_seconds()))
    if elapsed >= cooldown_seconds:
        return ''
    remaining = cooldown_seconds - elapsed
    return 'cooldown {}s remaining after push by {}/{}'.format(
        remaining,
        latest.get('task_id') or 'unknown-task',
        latest.get('agent') or 'unknown-agent',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_checkout_root(current_root: Optional[object]) -> Path:
    """Resolve the current checkout root for coordination helpers."""
    if current_root is None:
        return Path.cwd().resolve()
    return Path(str(current_root)).resolve()


def _latest_push_event(events: List[Dict[str, object]]) -> Dict[str, object]:
    latest: Dict[str, object] = {}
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


def _primary_worktree_state_error(status: DynamicValue) -> str:
    """Return primary-worktree drift errors for commit coordination."""
    if status.primary_matches_expected:
        return ''
    if status.primary_is_dirty:
        return (
            'Primary checkout {} drifted to {} and is dirty. Repair the primary worktree '
            'manually before continuing.'
        ).format(
            status.primary_worktree.path.as_posix(),
            status.primary_worktree.branch or 'DETACHED',
        )
    return (
        'Primary checkout {} drifted to {}. Run '
        '`di-effect repo check worktree primary-branch --repair` before committing.'
    ).format(
        status.primary_worktree.path.as_posix(),
        status.primary_worktree.branch or 'DETACHED',
    )
