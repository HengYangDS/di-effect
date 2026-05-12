"""Control-plane scoring and analysis.

Responsibility: Analyze control-plane task state and score candidates for focus selection.
Usage: Call analyze_state() for warnings/suggestions and select_candidate() for next tasks.
Boundary: Pure scoring logic; no persistence or I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from typing_extensions import TypedDict

from di_effect_cli.control_plane.core.time import parse_ts
from di_effect_cli.control_plane.payload.coercion import object_dict
from di_effect_cli.control_plane.payload.coercion import object_list
from di_effect_cli.control_plane.state.analysis.control.coordination import build_coordination_state
from di_effect_cli.control_plane.state.analysis.task.convergence import (
    resolve_task_convergence_profiles_sources,
)
from di_effect_cli.control_plane.state.storage.tasks import unresolved_dependency_entries
from di_effect_core.normalize.numbers import normalize_float
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_stdlib.runtime.time import utc_datetime
from di_effect_tooling.repo.control_plane.checkout import canonical_checkout_metadata
from di_effect_tooling.repo.control_plane.checkout import same_worktree_root

# ============================================================================
# Public API
# ============================================================================


class StateAnalysis(TypedDict):
    """Structured diagnostics analysis output."""

    warnings: List[str]
    suggestions: List[str]


def analyze_state(
    tasks: Dict[str, Dict],
    leases: Dict[str, Dict],
) -> StateAnalysis:
    """Analyze control-plane state and return warnings/suggestions."""
    coordination = build_coordination_state(tasks, leases)
    warnings, suggestions = _initial_analysis_lines(coordination, leases)
    now = utc_datetime()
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
    score_config: Dict[str, object],
    *,
    task_executions: Optional[Dict[str, Dict[str, object]]] = None,
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
) -> Optional[Dict]:
    """Select the highest scoring candidate task."""
    active_files = set()
    coordination = build_coordination_state(tasks, leases)
    for task_id, lease in leases.items():
        if lease.get('stale'):
            continue
        task = tasks.get(task_id)
        if not task:
            continue
        for file_path in object_list(task.get('files')):
            if file_path:
                active_files.add(file_path)
    now = utc_datetime()
    convergence_profiles = resolve_task_convergence_profiles_sources(
        tasks=tasks,
        leases=leases,
        task_executions=task_executions,
        root=root,
        handoffs_dir=handoffs_dir,
    )
    candidates: List[Dict] = []
    for task in tasks.values():
        unresolved_dependencies = unresolved_dependency_entries(task, tasks)
        scored = _score_task(
            task=task,
            lease=leases.get(str(task.get('id') or '').strip()),
            convergence_profile=convergence_profiles.get(str(task.get('id') or '').strip()) or {},
            include_stale=include_stale,
            avoid_overlap=avoid_overlap,
            active_files=active_files,
            task_coordination=coordination['tasks'].get(str(task.get('id') or '').strip()) or {},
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
    coordination: Dict[str, object],
    leases: Dict[str, Dict],
) -> Tuple[List[str], List[str]]:
    """Return top-level analysis lines prior to per-task evaluation."""
    warnings: List[str] = text_tokens(coordination.get('warnings'))
    suggestions: List[str] = []
    shared_worktree_warnings, shared_worktree_suggestions = _shared_worktree_lease_warnings(leases)
    warnings.extend(shared_worktree_warnings)
    suggestions.extend(shared_worktree_suggestions)
    return warnings, suggestions


def _task_analysis_lines(
    *,
    task: Dict[str, object],
    lease: Optional[Dict[str, object]],
    task_coordination: Dict[str, object],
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
        warnings.append(f'Task {task_id} has no title.')
    if status == 'now' and not lease:
        warnings.append(f'Task {task_id} is in now without an active lease.')
        suggestions.append(f'Lease {task_id} (now without active lease).')
    if status == 'blocked' and not task.get('reason'):
        warnings.append(f'Task {task_id} is blocked without a reason.')
    if lease and status != 'now':
        warnings.append(f'Task {task_id} has an active lease but status is {status}.')
    _append_dependency_analysis(task_id, unresolved_dependencies, warnings, suggestions)
    if status == 'next' and not lease and not unresolved_dependencies:
        suggestions.append(f'Lease {task_id} (next without active lease).')
    _append_commit_cadence_analysis(task, task_id, lease, now, warnings, suggestions)
    _append_shared_ownership_suggestion(task_coordination, task_id, suggestions)
    if _push_pending(task) and status in ('now', 'done'):
        suggestions.append(f'Push {task_id} when ready (commit ahead of last push).')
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
        ['{}({})'.format(item['task_id'], item['status']) for item in unresolved_dependencies]
    )
    warnings.append(f'Task {task_id} is gated by dependencies: {detail}.')
    suggestions.append(
        'Resolve dependencies before acquiring lease for {}: {}.'.format(
            task_id,
            ', '.join([str(item['task_id']) for item in unresolved_dependencies]),
        )
    )


def _append_commit_cadence_analysis(
    task: Dict[str, object],
    task_id: str,
    lease: Optional[Dict[str, object]],
    now: datetime,
    warnings: List[str],
    suggestions: List[str],
) -> None:
    """Append commit-cadence warnings and suggestions for one task."""
    commit_cadence_minutes = int_token(task.get('commit_cadence_minutes'))
    if not commit_cadence_minutes or not lease or lease.get('stale'):
        return
    commit_age_min = _minutes_since(task.get('last_commit_ts'), now)
    if commit_age_min is not None and commit_age_min <= float(commit_cadence_minutes):
        return
    detail = (
        'no commit recorded'
        if commit_age_min is None
        else f'last commit {int(commit_age_min)}m ago > {commit_cadence_minutes}m'
    )
    warnings.append(f'Task {task_id} missed commit cadence ({detail}).')
    suggestions.append(f'Plan or commit {task_id} to restore cadence ({commit_cadence_minutes}m).')


def _append_shared_ownership_suggestion(
    task_coordination: Dict[str, object],
    task_id: str,
    suggestions: List[str],
) -> None:
    """Append shared-file ownership guidance for one task."""
    invalid_shared_ownership_files = text_tokens(
        task_coordination.get('invalid_shared_ownership_files')
    )
    if invalid_shared_ownership_files:
        suggestions.append(
            'Fix shared-file ownership for {}: {}.'.format(
                task_id,
                ', '.join(invalid_shared_ownership_files),
            )
        )


def _lease_analysis_lines(
    task_id: str,
    lease: Dict[str, object],
    tasks: Dict[str, Dict],
) -> Tuple[List[str], List[str]]:
    """Return warnings and suggestions for one lease row."""
    warnings: List[str] = []
    suggestions: List[str] = []
    if lease.get('stale'):
        warnings.append('Lease for {} is stale (agent: {}).'.format(task_id, lease['agent']))
        suggestions.append(f'Take over stale lease {task_id} with --force.')
    if task_id not in tasks:
        warnings.append(f'Lease {task_id} has no matching task.')
    return warnings, suggestions


def _score_task(
    *,
    task: Dict[str, object],
    lease: Optional[Dict[str, object]],
    convergence_profile: Dict[str, object],
    include_stale: bool,
    avoid_overlap: bool,
    active_files: set,
    task_coordination: Dict[str, object],
    unresolved_dependencies: List[Dict[str, object]],
    score_config: Dict[str, object],
    now: datetime,
) -> Optional[Dict[str, object]]:
    task_id = str(task.get('id') or '').strip()
    status = str(task.get('status') or 'next').strip() or 'next'
    if not _candidate_is_eligible(status, lease, include_stale, unresolved_dependencies):
        return None

    start_gap_fields = object_list(convergence_profile.get('start_gap_fields'))
    owner_wip_blocking_task_ids = object_list(
        convergence_profile.get('owner_wip_blocking_task_ids')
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
    if owner_wip_blocking_task_ids:
        reasons.append('owner-surface WIP cap')
    return {
        'task_id': task_id,
        'score': round(score, 2),
        'reasons': reasons,
        'stale': bool(lease and lease.get('stale')),
        'overlap': blocked_overlap_files + shared_overlap_files,
        'blocked_overlap': blocked_overlap_files,
        'shared_overlap': shared_overlap_files,
        'status': status,
        **convergence_profile,
    }


def _candidate_is_eligible(
    status: str,
    lease: Optional[Dict[str, object]],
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
    task: Dict[str, object],
    task_coordination: Dict[str, object],
    active_files: set,
    avoid_overlap: bool,
) -> Tuple[List[str], List[str]]:
    """Return blocked and shared overlap files for one task."""
    blocked_overlap_files: List[str] = []
    shared_overlap_files: List[str] = []
    if not avoid_overlap:
        return blocked_overlap_files, shared_overlap_files
    shared_files = set(text_tokens(task_coordination.get('owned_shared_files')))
    shared_files.update(text_tokens(task_coordination.get('non_owned_shared_files')))
    for file_path in text_tokens(task.get('files')):
        if not file_path or file_path not in active_files:
            continue
        if file_path in shared_files:
            shared_overlap_files.append(file_path)
        else:
            blocked_overlap_files.append(file_path)
    return blocked_overlap_files, shared_overlap_files


def _base_score(
    status: str,
    lease: Optional[Dict[str, object]],
    score_config: Dict[str, object],
) -> Tuple[float, List[str]]:
    """Return the base score and reasons derived from task status and lease state."""
    reasons = [f'status {status}']
    status_weight = object_dict(score_config.get('status_weight'))
    score = normalize_float(status_weight.get(status))
    if not lease:
        score += _score_float(score_config, 'unleased_bonus')
        reasons.append('unleased bonus')
        if status == 'now':
            score += _score_float(score_config, 'now_without_lease_bonus')
            reasons.append('now without active lease bonus')
    if lease and lease.get('stale'):
        score += _score_float(score_config, 'stale_lease_bonus')
        reasons.append('stale lease bonus')
    return score, reasons


def _apply_overlap_penalties(
    score: float,
    reasons: List[str],
    blocked_overlap_files: List[str],
    shared_overlap_files: List[str],
    score_config: Dict[str, object],
) -> float:
    """Apply overlap penalties to one candidate score."""
    if blocked_overlap_files:
        penalty = _score_float(score_config, 'overlap_penalty') * len(blocked_overlap_files)
        score -= penalty
        reasons.append('overlap penalty')
    if shared_overlap_files:
        penalty = _score_float(score_config, 'shared_overlap_penalty') * len(shared_overlap_files)
        score -= penalty
        reasons.append('shared overlap penalty')
    return score


def _apply_priority_weight(
    score: float,
    reasons: List[str],
    task: Dict[str, object],
    score_config: Dict[str, object],
) -> float:
    """Apply priority weight to one candidate score."""
    priority_value = int_token(task.get('priority'))
    if priority_value:
        score += priority_value * _score_float(score_config, 'priority_weight')
        reasons.append('priority weight')
    return score


def _apply_quality_penalties(
    score: float,
    reasons: List[str],
    task: Dict[str, object],
    status: str,
    score_config: Dict[str, object],
) -> float:
    """Apply metadata-quality penalties to one candidate score."""
    if task.get('title') == 'UNDEFINED':
        score -= _score_float(score_config, 'missing_title_penalty')
        reasons.append('missing title penalty')
    if not (task.get('files') or []):
        score -= _score_float(score_config, 'missing_files_penalty')
        reasons.append('missing files penalty')
    if status == 'blocked' and not task.get('reason'):
        score -= _score_float(score_config, 'blocked_missing_reason_penalty')
        reasons.append('blocked missing reason penalty')
    return score


def _apply_age_bonus(
    score: float,
    reasons: List[str],
    task: Dict[str, object],
    now: datetime,
    score_config: Dict[str, object],
) -> float:
    """Apply age bonus to one candidate score when task staleness warrants it."""
    updated = parse_ts(text_token(task.get('updated')) or None)
    if not updated:
        return score
    age_min = max(0.0, (now - updated).total_seconds() / 60.0)
    age_bonus = min(
        _score_float(score_config, 'max_age_bonus'),
        age_min * _score_float(score_config, 'age_minutes_weight'),
    )
    if age_bonus:
        score += age_bonus
        reasons.append('age bonus')
    return score


def _minutes_since(value: object, now: datetime) -> Optional[float]:
    parsed = parse_ts(str(value or ''))
    if not parsed:
        return None
    return max(0.0, (now - parsed).total_seconds() / 60.0)


def _push_pending(task: Dict[str, object]) -> bool:
    last_commit = parse_ts(str(task.get('last_commit_ts') or ''))
    if not last_commit:
        return False
    last_push = parse_ts(str(task.get('last_push_ts') or ''))
    if not last_push:
        return True
    return last_commit > last_push


def _score_float(score_config: Dict[str, object], key: str) -> float:
    return normalize_float(score_config.get(key))


def _shared_worktree_lease_warnings(
    leases: Dict[str, Dict[str, object]],
) -> Tuple[List[str], List[str]]:
    warnings: List[str] = []
    suggestions: List[str] = []
    active_leases = [lease for lease in leases.values() if not lease.get('stale')]
    active_lease_metadata = [(lease, canonical_checkout_metadata(lease)) for lease in active_leases]
    for lease, checkout_metadata in active_lease_metadata:
        checkout_kind = text_token(checkout_metadata.get('checkout_kind'))
        if checkout_kind == 'primary':
            warnings.append(
                'Task {} is leased from the primary checkout.'.format(
                    lease.get('task_id') or 'unknown-task'
                )
            )
            suggestions.append(
                'Move {} into its linked task worktree before continuing.'.format(
                    lease.get('task_id') or 'that task'
                )
            )
        task_branch = str(lease.get('task_branch') or '').strip()
        checkout_branch = text_token(checkout_metadata.get('checkout_branch'))
        if task_branch and checkout_branch and task_branch != checkout_branch:
            warnings.append(
                'Task {} lease branch drifted: expected {}, current {}.'.format(
                    lease.get('task_id') or 'unknown-task',
                    task_branch,
                    checkout_branch,
                )
            )
    seen_roots: List[str] = []
    for _lease, checkout_metadata in active_lease_metadata:
        root = text_token(checkout_metadata.get('checkout_root'))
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
                '{}({})'.format(
                    item.get('task_id') or 'unknown-task',
                    item.get('agent') or 'unknown-agent',
                )
                for item in sorted(colliding, key=lambda entry: str(entry.get('task_id') or ''))
            ]
        )
        warnings.append(f'Active leases share one worktree: {preview}.')
        suggestions.append('Split those tasks into separate linked worktrees.')
    return warnings, suggestions
