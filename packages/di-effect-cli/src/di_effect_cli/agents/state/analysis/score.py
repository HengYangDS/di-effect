"""Control-plane scoring and analysis.

Responsibility: Analyze control-plane task state and score candidates for focus selection.
Usage: Call analyze_state() for warnings/suggestions and select_candidate() for next tasks.
Boundary: Pure scoring logic; no persistence or I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import TypedDict

from di_effect_cli.agents.core.time import parse_ts
from di_effect_cli.agents.core.worktree import canonical_checkout_metadata
from di_effect_cli.agents.core.worktree_roots import same_worktree_root
from di_effect_cli.agents.state.analysis.closeout_contract import (
    resolve_task_owner_surface_wip,
)
from di_effect_cli.agents.state.analysis.closeout_contract import resolve_task_start_contract
from di_effect_cli.agents.state.analysis.coordination import build_coordination_state
from di_effect_cli.agents.state.storage.tasks import unresolved_dependency_entries

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'StateAnalysis',
    'analyze_state',
    'select_candidate',
]

# ============================================================================
# Public API
# ============================================================================


class StateAnalysis(TypedDict):
    """Structured diagnostics analysis output.

    Attributes:
        warnings (List[str]): Warning lines derived from state analysis.
        suggestions (List[str]): Suggested operator follow-up actions.
    """

    warnings: List[str]
    suggestions: List[str]


def analyze_state(
    tasks: Dict[str, Dict],
    leases: Dict[str, Dict],
) -> StateAnalysis:
    """Analyze control-plane state and return warnings/suggestions.

    Args:
        tasks (Dict[str, Dict]): Task mapping from build_state.
        leases (Dict[str, Dict]): Lease mapping from load_leases.

    Returns:
        StateAnalysis: Warnings and suggestions lists.
    """
    coordination = build_coordination_state(tasks, leases)
    warnings, suggestions = _initial_analysis_lines(coordination, leases)
    now = datetime.now(timezone.utc)
    for task in sorted(tasks.values(), key=lambda item: str(item.get('id', ''))):
        task_warnings, task_suggestions = _task_analysis_lines(
            task=task,
            lease=leases.get(task['id']),
            task_coordination=coordination['tasks'].get(task['id']) or {},
            tasks=tasks,
            now=now,
        )
        warnings.extend(task_warnings)
        suggestions.extend(task_suggestions)
    for task_id, lease in sorted(leases.items(), key=lambda item: item[0]):
        lease_warnings, lease_suggestions = _lease_analysis_lines(task_id, lease, tasks)
        warnings.extend(lease_warnings)
        suggestions.extend(lease_suggestions)
    return StateAnalysis(warnings=warnings, suggestions=suggestions)


def select_candidate(
    tasks: Dict[str, Dict],
    leases: Dict[str, Dict],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, Any],
    *,
    task_executions: Optional[Dict[str, Dict]] = None,
) -> Optional[Dict]:
    """Select the highest scoring candidate task.

    Args:
        tasks (Dict[str, Dict]): Task mapping from build_state.
        leases (Dict[str, Dict]): Lease mapping from load_leases.
        include_stale (bool): Whether to include stale leases.
        avoid_overlap (bool): Whether to penalize file overlaps.
        score_config (Dict[str, Any]): Scoring configuration mapping.

    Returns:
        Optional[Dict]: Candidate metadata when available.
    """
    active_files = set()
    coordination = build_coordination_state(tasks, leases)
    for task_id, lease in leases.items():
        if lease.get('stale'):
            continue
        task = tasks.get(task_id)
        if not task:
            continue
        for file_path in task.get('files') or []:
            if file_path:
                active_files.add(file_path)
    now = datetime.now(timezone.utc)
    candidates: List[Dict] = []
    for task in tasks.values():
        unresolved_dependencies = unresolved_dependency_entries(task, tasks)
        scored = _score_task(
            task=task,
            tasks=tasks,
            leases=leases,
            lease=leases.get(task['id']),
            task_executions=task_executions,
            include_stale=include_stale,
            avoid_overlap=avoid_overlap,
            active_files=active_files,
            task_coordination=coordination['tasks'].get(task['id']) or {},
            unresolved_dependencies=unresolved_dependencies,
            score_config=score_config,
            now=now,
        )
        if not scored:
            continue
        candidates.append(scored)
    if not candidates:
        return None
    candidates.sort(
        key=lambda item: (
            0 if bool(item.get('start_ready')) else 1,
            0 if bool(item.get('owner_wip_ready', True)) else 1,
            -item['score'],
            item['task_id'],
        )
    )
    return candidates[0]


# ============================================================================
# Private Helpers
# ============================================================================


def _initial_analysis_lines(
    coordination: Dict[str, Any],
    leases: Dict[str, Dict],
) -> Tuple[List[str], List[str]]:
    """Return top-level analysis lines prior to per-task evaluation."""
    warnings: List[str] = list(coordination['warnings'])
    suggestions: List[str] = []
    shared_worktree_warnings, shared_worktree_suggestions = _shared_worktree_lease_warnings(leases)
    warnings.extend(shared_worktree_warnings)
    suggestions.extend(shared_worktree_suggestions)
    return warnings, suggestions


def _task_analysis_lines(
    *,
    task: Dict[str, Any],
    lease: Optional[Dict[str, Any]],
    task_coordination: Dict[str, Any],
    tasks: Dict[str, Dict],
    now: datetime,
) -> Tuple[List[str], List[str]]:
    """Return warnings and suggestions for one task."""
    task_id = str(task.get('id') or '').strip()
    status = str(task.get('status') or '').strip()
    warnings: List[str] = []
    suggestions: List[str] = []
    unresolved_dependencies = unresolved_dependency_entries(task, tasks)
    if task.get('title') == 'UNDEFINED':
        warnings.append('Task {0} has no title.'.format(task_id))
    if status == 'now' and not lease:
        warnings.append('Task {0} is in now without an active lease.'.format(task_id))
        suggestions.append('Lease {0} (now without active lease).'.format(task_id))
    if status == 'blocked' and not task.get('reason'):
        warnings.append('Task {0} is blocked without a reason.'.format(task_id))
    if lease and status != 'now':
        warnings.append('Task {0} has an active lease but status is {1}.'.format(task_id, status))
    _append_dependency_analysis(task_id, unresolved_dependencies, warnings, suggestions)
    if status == 'next' and not lease and not unresolved_dependencies:
        suggestions.append('Lease {0} (next without active lease).'.format(task_id))
    _append_commit_cadence_analysis(task, task_id, lease, now, warnings, suggestions)
    _append_shared_ownership_suggestion(task_coordination, task_id, suggestions)
    if _push_pending(task) and status in ('now', 'done'):
        suggestions.append('Push {0} when ready (commit ahead of last push).'.format(task_id))
    return warnings, suggestions


def _append_dependency_analysis(
    task_id: str,
    unresolved_dependencies: List[Dict[str, object]],
    warnings: List[str],
    suggestions: List[str],
) -> None:
    """Append dependency-derived warnings and suggestions for one task."""
    if not unresolved_dependencies:
        return
    detail = ', '.join(
        ['{0}({1})'.format(item['task_id'], item['status']) for item in unresolved_dependencies]
    )
    warnings.append('Task {0} is gated by dependencies: {1}.'.format(task_id, detail))
    suggestions.append(
        'Resolve dependencies before acquiring lease for {0}: {1}.'.format(
            task_id,
            ', '.join([str(item['task_id']) for item in unresolved_dependencies]),
        )
    )


def _append_commit_cadence_analysis(
    task: Dict[str, Any],
    task_id: str,
    lease: Optional[Dict[str, Any]],
    now: datetime,
    warnings: List[str],
    suggestions: List[str],
) -> None:
    """Append commit-cadence warnings and suggestions for one task."""
    commit_cadence_minutes = _safe_int(task.get('commit_cadence_minutes'))
    if not commit_cadence_minutes or not lease or lease.get('stale'):
        return
    commit_age_min = _minutes_since(task.get('last_commit_ts'), now)
    if commit_age_min is not None and commit_age_min <= float(commit_cadence_minutes):
        return
    detail = (
        'no commit recorded'
        if commit_age_min is None
        else 'last commit {0}m ago > {1}m'.format(
            int(commit_age_min),
            commit_cadence_minutes,
        )
    )
    warnings.append('Task {0} missed commit cadence ({1}).'.format(task_id, detail))
    suggestions.append(
        'Plan or commit {0} to restore cadence ({1}m).'.format(
            task_id,
            commit_cadence_minutes,
        )
    )


def _append_shared_ownership_suggestion(
    task_coordination: Dict[str, Any],
    task_id: str,
    suggestions: List[str],
) -> None:
    """Append shared-file ownership guidance for one task."""
    invalid_shared_ownership_files = list(
        task_coordination.get('invalid_shared_ownership_files') or []
    )
    if invalid_shared_ownership_files:
        suggestions.append(
            'Fix shared-file ownership for {0}: {1}.'.format(
                task_id,
                ', '.join(invalid_shared_ownership_files),
            )
        )


def _lease_analysis_lines(
    task_id: str,
    lease: Dict[str, Any],
    tasks: Dict[str, Dict],
) -> Tuple[List[str], List[str]]:
    """Return warnings and suggestions for one lease row."""
    warnings: List[str] = []
    suggestions: List[str] = []
    if lease.get('stale'):
        warnings.append('Lease for {0} is stale (agent: {1}).'.format(task_id, lease['agent']))
        suggestions.append('Take over stale lease {0} with --force.'.format(task_id))
    if task_id not in tasks:
        warnings.append('Lease {0} has no matching task.'.format(task_id))
    return warnings, suggestions


def _score_task(
    *,
    task: Dict[str, Any],
    tasks: Dict[str, Dict],
    leases: Dict[str, Dict],
    lease: Optional[Dict[str, Any]],
    task_executions: Optional[Dict[str, Dict]],
    include_stale: bool,
    avoid_overlap: bool,
    active_files: set,
    task_coordination: Dict[str, Any],
    unresolved_dependencies: List[Dict[str, object]],
    score_config: Dict[str, Any],
    now: datetime,
) -> Optional[Dict[str, Any]]:
    status = task.get('status') or 'next'
    if not _candidate_is_eligible(status, lease, include_stale, unresolved_dependencies):
        return None

    start_contract = resolve_task_start_contract(
        task=task,
        transition_capsule=task.get('transition_capsule'),
    )
    start_gap_fields = list(start_contract.get('start_gap_fields') or [])
    owner_surface_wip = resolve_task_owner_surface_wip(
        task_id=str(task.get('id') or '').strip(),
        task=task,
        tasks=tasks,
        leases=leases,
        task_executions=task_executions,
    )
    blocked_overlap_files, shared_overlap_files = _collect_overlap_files(
        task=task,
        task_coordination=task_coordination,
        active_files=active_files,
        avoid_overlap=avoid_overlap,
    )
    score, reasons = _base_score(status, lease, score_config)
    score = _apply_overlap_penalties(
        score,
        reasons,
        blocked_overlap_files,
        shared_overlap_files,
        score_config,
    )
    score = _apply_priority_weight(score, reasons, task, score_config)
    score = _apply_quality_penalties(score, reasons, task, status, score_config)
    score = _apply_age_bonus(score, reasons, task, now, score_config)
    if start_gap_fields:
        reasons.append('start contract gap')
    owner_wip_blocking_task_ids = list(owner_surface_wip.get('wip_blocking_task_ids') or [])
    if owner_wip_blocking_task_ids:
        reasons.append('owner-surface WIP cap')
    return {
        'task_id': task['id'],
        'score': round(score, 2),
        'reasons': reasons,
        'stale': bool(lease and lease.get('stale')),
        'overlap': blocked_overlap_files + shared_overlap_files,
        'blocked_overlap': blocked_overlap_files,
        'shared_overlap': shared_overlap_files,
        'status': status,
        'start_contract': start_contract,
        'start_gap_fields': start_gap_fields,
        'start_ready': bool(start_contract.get('start_ready')),
        'owner_surface_wip': owner_surface_wip,
        'owner_wip_blocking_task_ids': owner_wip_blocking_task_ids,
        'owner_wip_ready': bool(owner_surface_wip.get('wip_cap_ready', True)),
    }


def _candidate_is_eligible(
    status: str,
    lease: Optional[Dict[str, Any]],
    include_stale: bool,
    unresolved_dependencies: List[Dict[str, object]],
) -> bool:
    """Return whether one task qualifies for candidate scoring."""
    if status == 'done':
        return False
    if lease and not lease.get('stale'):
        return False
    if lease and lease.get('stale') and not include_stale:
        return False
    if not lease and status not in ('now', 'next', 'blocked'):
        return False
    return not unresolved_dependencies


def _collect_overlap_files(
    *,
    task: Dict[str, Any],
    task_coordination: Dict[str, Any],
    active_files: set,
    avoid_overlap: bool,
) -> Tuple[List[str], List[str]]:
    """Return blocked and shared overlap files for one task."""
    blocked_overlap_files: List[str] = []
    shared_overlap_files: List[str] = []
    if not avoid_overlap:
        return blocked_overlap_files, shared_overlap_files
    shared_files = set(task_coordination.get('owned_shared_files') or [])
    shared_files.update(task_coordination.get('non_owned_shared_files') or [])
    for file_path in task.get('files') or []:
        if not file_path or file_path not in active_files:
            continue
        if file_path in shared_files:
            shared_overlap_files.append(file_path)
        else:
            blocked_overlap_files.append(file_path)
    return blocked_overlap_files, shared_overlap_files


def _base_score(
    status: str,
    lease: Optional[Dict[str, Any]],
    score_config: Dict[str, Any],
) -> Tuple[float, List[str]]:
    """Return the base score and reasons derived from task status and lease state."""
    reasons = ['status {0}'.format(status)]
    score = float(score_config.get('status_weight', {}).get(status, 0))
    if not lease:
        score += float(score_config.get('unleased_bonus', 0))
        reasons.append('unleased bonus')
        if status == 'now':
            score += float(score_config.get('now_without_lease_bonus', 0))
            reasons.append('now without active lease bonus')
    if lease and lease.get('stale'):
        score += float(score_config.get('stale_lease_bonus', 0))
        reasons.append('stale lease bonus')
    return score, reasons


def _apply_overlap_penalties(
    score: float,
    reasons: List[str],
    blocked_overlap_files: List[str],
    shared_overlap_files: List[str],
    score_config: Dict[str, Any],
) -> float:
    """Apply overlap penalties to one candidate score."""
    if blocked_overlap_files:
        penalty = float(score_config.get('overlap_penalty', 0)) * len(blocked_overlap_files)
        score -= penalty
        reasons.append('overlap penalty')
    if shared_overlap_files:
        penalty = float(score_config.get('shared_overlap_penalty', 0)) * len(shared_overlap_files)
        score -= penalty
        reasons.append('shared overlap penalty')
    return score


def _apply_priority_weight(
    score: float,
    reasons: List[str],
    task: Dict[str, Any],
    score_config: Dict[str, Any],
) -> float:
    """Apply priority weight to one candidate score."""
    priority_value = _safe_int(task.get('priority'))
    if priority_value:
        score += priority_value * float(score_config.get('priority_weight', 0))
        reasons.append('priority weight')
    return score


def _apply_quality_penalties(
    score: float,
    reasons: List[str],
    task: Dict[str, Any],
    status: str,
    score_config: Dict[str, Any],
) -> float:
    """Apply metadata-quality penalties to one candidate score."""
    if task.get('title') == 'UNDEFINED':
        score -= float(score_config.get('missing_title_penalty', 0))
        reasons.append('missing title penalty')
    if not (task.get('files') or []):
        score -= float(score_config.get('missing_files_penalty', 0))
        reasons.append('missing files penalty')
    if status == 'blocked' and not task.get('reason'):
        score -= float(score_config.get('blocked_missing_reason_penalty', 0))
        reasons.append('blocked missing reason penalty')
    return score


def _apply_age_bonus(
    score: float,
    reasons: List[str],
    task: Dict[str, Any],
    now: datetime,
    score_config: Dict[str, Any],
) -> float:
    """Apply age bonus to one candidate score when task staleness warrants it."""
    updated = parse_ts(task.get('updated'))
    if not updated:
        return score
    age_min = max(0.0, (now - updated).total_seconds() / 60.0)
    age_bonus = min(
        float(score_config.get('max_age_bonus', 0)),
        age_min * float(score_config.get('age_minutes_weight', 0)),
    )
    if age_bonus:
        score += age_bonus
        reasons.append('age bonus')
    return score


def _minutes_since(value: Any, now: datetime) -> Optional[float]:
    parsed = parse_ts(str(value or ''))
    if not parsed:
        return None
    return max(0.0, (now - parsed).total_seconds() / 60.0)


def _push_pending(task: Dict[str, Any]) -> bool:
    last_commit = parse_ts(str(task.get('last_commit_ts') or ''))
    if not last_commit:
        return False
    last_push = parse_ts(str(task.get('last_push_ts') or ''))
    if not last_push:
        return True
    return last_commit > last_push


def _safe_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _shared_worktree_lease_warnings(
    leases: Dict[str, Dict[str, Any]],
) -> Tuple[List[str], List[str]]:
    warnings: List[str] = []
    suggestions: List[str] = []
    active_leases = [lease for lease in leases.values() if not lease.get('stale')]
    active_lease_metadata = [(lease, canonical_checkout_metadata(lease)) for lease in active_leases]
    for lease, checkout_metadata in active_lease_metadata:
        checkout_kind = checkout_metadata['checkout_kind']
        if checkout_kind == 'primary':
            warnings.append(
                'Task {0} is leased from the primary checkout.'.format(
                    lease.get('task_id') or 'unknown-task'
                )
            )
            suggestions.append(
                'Move {0} into its linked task worktree before continuing.'.format(
                    lease.get('task_id') or 'that task'
                )
            )
        task_branch = str(lease.get('task_branch') or '').strip()
        checkout_branch = checkout_metadata['checkout_branch']
        if task_branch and checkout_branch and task_branch != checkout_branch:
            warnings.append(
                'Task {0} lease branch drifted: expected {1}, current {2}.'.format(
                    lease.get('task_id') or 'unknown-task',
                    task_branch,
                    checkout_branch,
                )
            )
    seen_roots: List[str] = []
    for _lease, checkout_metadata in active_lease_metadata:
        root = checkout_metadata['checkout_root']
        if not root or root in seen_roots:
            continue
        seen_roots.append(root)
        colliding = [
            item
            for item, item_metadata in active_lease_metadata
            if same_worktree_root(root, item_metadata['checkout_root'])
        ]
        if len(colliding) <= 1:
            continue
        preview = ', '.join(
            [
                '{0}({1})'.format(
                    item.get('task_id') or 'unknown-task',
                    item.get('agent') or 'unknown-agent',
                )
                for item in sorted(colliding, key=lambda entry: str(entry.get('task_id') or ''))
            ]
        )
        warnings.append('Active leases share one worktree: {0}.'.format(preview))
        suggestions.append('Split those tasks into separate linked worktrees.')
    return warnings, suggestions
