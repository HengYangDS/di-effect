"""Claim command guardrail helpers.

Responsibility: Validate claim takeover, coordination, and convergence constraints.
Usage: Import from claim command handlers before mutating claim projection state.
Boundary: Reads only local control-plane claim and execution projections; no CLI interaction.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from pathlib import Path
from typing import Dict
from typing import List
from typing import cast

from di_effect_cli.agents.core.constants import DEFAULT_CLAIM_TTL_MIN
from di_effect_cli.agents.io.json import read_json
from di_effect_cli.agents.state.coordination import build_coordination_state
from di_effect_cli.agents.state.executions import active_execution_for_task
from di_effect_cli.agents.state.executions import load_executions

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'claim_binding_error',
    'claim_convergence_error',
    'claim_coordination_error',
    'claim_dependency_error',
    'claim_takeover_error',
]

# ============================================================================
# Public API
# ============================================================================


def claim_binding_error(task_id: str, binding: object) -> str:
    """Return binding validation errors for one claim attempt.

    Args:
        task_id (str): Task identifier being claimed.
        binding (object): Resolved worktree binding for the task branch.

    Returns:
        str: Empty string when the binding is valid; otherwise one blocking error message.
    """
    current_checkout_kind = str(getattr(binding, 'current_checkout_kind', '') or '').strip()
    current_branch = str(getattr(binding, 'current_branch', '') or '').strip()
    task_branch = str(getattr(binding, 'task_branch', '') or '').strip()
    primary_expected_branch = str(getattr(binding, 'primary_expected_branch', '') or '').strip()
    primary_root = getattr(binding, 'primary_root', None)
    expected_checkout_root = getattr(binding, 'expected_task_worktree_path', None)
    if not getattr(binding, 'primary_matches_expected', False):
        return (
            'Primary checkout must remain on {0} before claiming tasks. Repair {1} first.'
        ).format(
            primary_expected_branch or 'dev',
            primary_root.as_posix() if primary_root is not None else 'the primary checkout',
        )
    if current_checkout_kind == 'primary':
        return (
            'Refusing to claim {0} from the primary checkout. Use linked worktree {1} '
            'on branch {2}.'
        ).format(
            task_id,
            expected_checkout_root.as_posix()
            if expected_checkout_root is not None
            else 'for this task',
            task_branch or 'task/{0}'.format(task_id),
        )
    if not current_branch or current_branch != task_branch:
        return ('Current worktree is on {0}; task {1} must be claimed from branch {2}.').format(
            current_branch or 'DETACHED',
            task_id,
            task_branch or 'task/{0}'.format(task_id),
        )
    return ''


def claim_dependency_error(task: Dict, tasks: Dict[str, Dict]) -> str:
    """Return unresolved dependency errors for one claim attempt.

    Args:
        task (Dict): Task payload under validation.
        tasks (Dict[str, Dict]): Task state keyed by task id.

    Returns:
        str: Empty string when dependencies are satisfied; otherwise one blocking error message.
    """
    unresolved = []
    for dependency_id in task.get('depends_on_task_ids') or []:
        dependency_task = tasks.get(dependency_id) or {}
        dependency_status = str(dependency_task.get('status') or 'missing').strip() or 'missing'
        if dependency_status == 'done':
            continue
        unresolved.append('{0}({1})'.format(dependency_id, dependency_status))
    if not unresolved:
        return ''
    return 'Task is blocked by unresolved dependencies: {0}.'.format(', '.join(unresolved))


def claim_takeover_error(*, claim_path: Path, force: bool) -> str:
    """Return takeover validation errors for an existing claim file.

    Args:
        claim_path (Path): Claim lock file for the task.
        force (bool): Whether stale-claim takeover was explicitly requested.

    Returns:
        str: Empty string when takeover is allowed; otherwise one blocking error message.
    """
    if not claim_path.exists():
        return ''
    data = read_json(claim_path) or {}
    if not force:
        return 'Task already claimed. Use --force only for stale claims.'
    if not _claim_is_stale(claim_path, data):
        return 'Claim is active. Takeover allowed only for stale claims.'
    try:
        claim_path.unlink()
    except OSError:
        return 'Failed to remove stale claim.'
    return ''


def claim_coordination_error(
    *,
    task_id: str,
    tasks: Dict[str, Dict],
    claims: Dict[str, Dict],
    binding: object,
) -> str:
    """Return coordination failures that must block a new claim.

    Args:
        task_id (str): Task identifier being claimed.
        tasks (Dict[str, Dict]): Task state keyed by task id.
        claims (Dict[str, Dict]): Active claim payloads keyed by task id.
        binding (object): Resolved worktree binding for the task branch.

    Returns:
        str: Empty string when coordination state is safe; otherwise one blocking error message.
    """
    checkout_conflicts = _active_checkout_conflict_task_ids(
        task_id=task_id,
        claims=claims,
        binding=binding,
    )
    if checkout_conflicts:
        checkout_root = _binding_checkout_root(binding)
        return (
            'Checkout {0} already has active claims for tasks: {1}. '
            'Claim tasks from isolated linked task worktrees.'
        ).format(checkout_root or '(unknown)', ', '.join(checkout_conflicts))
    coordination = build_coordination_state(tasks, claims)
    task_reports = coordination.get('tasks')
    report = task_reports.get(task_id) if isinstance(task_reports, dict) else {}
    blocked_files = _normalized_report_list(report, 'blocked_overlap_files')
    foreign_overlap_task_ids = _normalized_report_list(report, 'foreign_active_overlap_task_ids')
    if blocked_files and foreign_overlap_task_ids:
        return (
            'Task {0} overlaps active tasks {1} without a valid shared-file contract: {2}.'
        ).format(
            task_id,
            ', '.join(foreign_overlap_task_ids),
            ', '.join(blocked_files),
        )
    invalid_files = _normalized_report_list(report, 'invalid_shared_ownership_files')
    if invalid_files and foreign_overlap_task_ids:
        return ('Task {0} has invalid shared-file ownership against active tasks {1}: {2}.').format(
            task_id,
            ', '.join(foreign_overlap_task_ids),
            ', '.join(invalid_files),
        )
    return ''


def claim_convergence_error(
    *,
    task_id: str,
    claim_path: Path,
    checkout_root: str,
    execution_id: str,
) -> str:
    """Return post-write convergence errors for claim and execution projections.

    Args:
        task_id (str): Task identifier that was just claimed.
        claim_path (Path): Claim lock file path written during the claim flow.
        checkout_root (str): Checkout root expected in both claim and execution projections.
        execution_id (str): Execution id expected in both claim and execution projections.

    Returns:
        str: Empty string when projections converge; otherwise one blocking error message.
    """
    normalized_execution_id = str(execution_id or '').strip()
    normalized_checkout_root = str(checkout_root or '').strip()
    if not claim_path.is_file():
        return 'Claim convergence failed for {0}: claim file missing.'.format(task_id)
    claim = read_json(claim_path) or {}
    if str(claim.get('execution_id') or '').strip() != normalized_execution_id:
        return 'Claim convergence failed for {0}: claim file execution mismatch.'.format(task_id)
    if str(claim.get('execution_disposition') or '').strip() != 'active':
        return 'Claim convergence failed for {0}: claim file is not active.'.format(task_id)
    if str(claim.get('checkout_root') or '').strip() != normalized_checkout_root:
        return 'Claim convergence failed for {0}: claim checkout mismatch.'.format(task_id)
    execution = active_execution_for_task(task_id, executions=load_executions()) or {}
    if str(execution.get('execution_id') or '').strip() != normalized_execution_id:
        return 'Claim convergence failed for {0}: execution registry mismatch.'.format(task_id)
    if str(execution.get('disposition') or '').strip() != 'active':
        return 'Claim convergence failed for {0}: execution registry is not active.'.format(task_id)
    if str(execution.get('checkout_root') or '').strip() != normalized_checkout_root:
        return 'Claim convergence failed for {0}: execution checkout mismatch.'.format(task_id)
    return ''


# ============================================================================
# Private Helpers
# ============================================================================


def _claim_is_stale(path: Path, data: Dict) -> bool:
    """Return whether one claim file is older than its declared TTL.

    Args:
        path (Path): Claim lock file to inspect.
        data (Dict): Parsed claim payload read from the lock file.

    Returns:
        bool: ``True`` when the claim age exceeds its declared TTL; otherwise ``False``.
    """
    ttl = int(data.get('ttl_minutes') or DEFAULT_CLAIM_TTL_MIN)
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > ttl * 60


def _active_checkout_conflict_task_ids(
    *,
    task_id: str,
    claims: Dict[str, Dict],
    binding: object,
) -> List[str]:
    """Return foreign active task ids already bound to the current checkout root.

    Args:
        task_id (str): Task identifier being claimed.
        claims (Dict[str, Dict]): Active claim payloads keyed by task id.
        binding (object): Resolved worktree binding for the task branch.

    Returns:
        List[str]: Sorted conflicting task ids already bound to the checkout root.
    """
    checkout_root = _binding_checkout_root(binding)
    if not checkout_root:
        return []
    conflicts: List[str] = []
    for other_task_id in sorted(claims):
        if other_task_id == task_id:
            continue
        claim = claims.get(other_task_id) or {}
        if claim.get('stale'):
            continue
        if str(claim.get('checkout_root') or '').strip() != checkout_root:
            continue
        conflicts.append(other_task_id)
    return conflicts


def _binding_checkout_root(binding: object) -> str:
    """Return the normalized checkout root string from one binding object.

    Args:
        binding (object): Resolved worktree binding object.

    Returns:
        str: Normalized checkout root string, or an empty string when unavailable.
    """
    current_root = getattr(binding, 'current_root', None)
    if current_root is None:
        return ''
    if hasattr(current_root, 'as_posix'):
        return str(current_root.as_posix()).strip()
    return str(current_root).strip()


def _normalized_report_list(report: object, key: str) -> List[str]:
    """Return one report list field as unique ordered strings.

    Args:
        report (object): Coordination report payload to inspect.
        key (str): Report field name expected to contain a list value.

    Returns:
        List[str]: Unique non-empty string values preserving source order.
    """
    if not isinstance(report, dict):
        return []
    raw = cast(Dict[str, object], report).get(key)
    if not isinstance(raw, list):
        return []
    normalized: List[str] = []
    for item in raw:
        value = str(item or '').strip()
        if value and value not in normalized:
            normalized.append(value)
    return normalized
