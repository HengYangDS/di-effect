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

from typing_extensions import TypedDict

from di_effect_cli.agents.core.time import parse_ts
from di_effect_cli.agents.core.worktree import same_worktree_root
from di_effect_cli.agents.state.coordination import build_coordination_state
from di_effect_cli.agents.state.tasks import unresolved_dependency_entries

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'StateAnalysis',
    'analyze_state',
    'select_candidate',
]

# ============================================================================
# Types and Constants
# ============================================================================


class StateAnalysis(TypedDict):
    """Structured diagnostics analysis output.

    Attributes:
        warnings (List[str]): Warning lines derived from state analysis.
        suggestions (List[str]): Suggested operator follow-up actions.
    """

    warnings: List[str]
    suggestions: List[str]


# ============================================================================
# Public API
# ============================================================================


def analyze_state(  # noqa: C901
    tasks: Dict[str, Dict],
    claims: Dict[str, Dict],
) -> StateAnalysis:
    """Analyze control-plane state and return warnings/suggestions.

    Args:
        tasks (Dict[str, Dict]): Task mapping from build_state.
        claims (Dict[str, Dict]): Claim mapping from load_claims.

    Returns:
        StateAnalysis: Warnings and suggestions lists.
    """
    coordination = build_coordination_state(tasks, claims)
    warnings: List[str] = list(coordination['warnings'])
    suggestions: List[str] = []
    shared_worktree_warnings, shared_worktree_suggestions = _shared_worktree_claim_warnings(claims)
    warnings.extend(shared_worktree_warnings)
    suggestions.extend(shared_worktree_suggestions)
    now = datetime.now(timezone.utc)
    for task in sorted(tasks.values(), key=lambda item: str(item.get('id', ''))):
        task_id = task['id']
        status = task.get('status')
        title = task.get('title')
        claim = claims.get(task_id)
        task_coordination = coordination['tasks'].get(task_id) or {}
        unresolved_dependencies = unresolved_dependency_entries(task, tasks)
        if title == 'UNDEFINED':
            warnings.append('Task {0} has no title.'.format(task_id))
        if status == 'now' and not claim:
            warnings.append('Task {0} is in now without a claim.'.format(task_id))
            suggestions.append('Claim {0} (now without claim).'.format(task_id))
        if status == 'blocked' and not task.get('reason'):
            warnings.append('Task {0} is blocked without a reason.'.format(task_id))
        if claim and status != 'now':
            warnings.append('Task {0} has a claim but status is {1}.'.format(task_id, status))
        if unresolved_dependencies:
            detail = ', '.join(
                [
                    '{0}({1})'.format(item['task_id'], item['status'])
                    for item in unresolved_dependencies
                ]
            )
            warnings.append('Task {0} is gated by dependencies: {1}.'.format(task_id, detail))
            suggestions.append(
                'Finish dependency tasks before claiming {0}: {1}.'.format(
                    task_id,
                    ', '.join([str(item['task_id']) for item in unresolved_dependencies]),
                )
            )
        if status == 'next' and not claim and not unresolved_dependencies:
            suggestions.append('Claim {0} (next unclaimed).'.format(task_id))
        commit_cadence_minutes = _safe_int(task.get('commit_cadence_minutes'))
        if commit_cadence_minutes and claim and not claim.get('stale'):
            commit_age_min = _minutes_since(task.get('last_commit_ts'), now)
            if commit_age_min is None or commit_age_min > float(commit_cadence_minutes):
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
        if task_coordination.get('invalid_shared_ownership_files'):
            suggestions.append(
                'Fix shared-file ownership for {0}: {1}.'.format(
                    task_id,
                    ', '.join(task_coordination['invalid_shared_ownership_files']),
                )
            )
        if _push_pending(task) and status in ('now', 'done'):
            suggestions.append('Push {0} when ready (commit ahead of last push).'.format(task_id))
    for task_id, claim in sorted(claims.items(), key=lambda item: item[0]):
        if claim.get('stale'):
            warnings.append('Claim for {0} is stale (agent: {1}).'.format(task_id, claim['agent']))
            suggestions.append('Take over stale claim {0} with --force.'.format(task_id))
        if task_id not in tasks:
            warnings.append('Claim {0} has no matching task.'.format(task_id))
    return StateAnalysis(warnings=warnings, suggestions=suggestions)


def select_candidate(
    tasks: Dict[str, Dict],
    claims: Dict[str, Dict],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, Any],
) -> Optional[Dict]:
    """Select the highest scoring candidate task.

    Args:
        tasks (Dict[str, Dict]): Task mapping from build_state.
        claims (Dict[str, Dict]): Claim mapping from load_claims.
        include_stale (bool): Whether to include stale claims.
        avoid_overlap (bool): Whether to penalize file overlaps.
        score_config (Dict[str, Any]): Scoring configuration mapping.

    Returns:
        Optional[Dict]: Candidate metadata when available.
    """
    active_files = set()
    coordination = build_coordination_state(tasks, claims)
    for task_id, claim in claims.items():
        if claim.get('stale'):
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
            claim=claims.get(task['id']),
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
    candidates.sort(key=lambda item: (-item['score'], item['task_id']))
    return candidates[0]


# ============================================================================
# Private Helpers
# ============================================================================


def _score_task(  # noqa: C901, PLR0912
    *,
    task: Dict[str, Any],
    claim: Optional[Dict[str, Any]],
    include_stale: bool,
    avoid_overlap: bool,
    active_files: set,
    task_coordination: Dict[str, Any],
    unresolved_dependencies: List[Dict[str, object]],
    score_config: Dict[str, Any],
    now: datetime,
) -> Optional[Dict[str, Any]]:
    status = task.get('status') or 'next'
    if status == 'done':
        return None
    if claim and not claim.get('stale'):
        return None
    if claim and claim.get('stale') and not include_stale:
        return None
    if not claim and status not in ('now', 'next', 'blocked'):
        return None
    if unresolved_dependencies:
        return None

    blocked_overlap_files: List[str] = []
    shared_overlap_files: List[str] = []
    if avoid_overlap:
        shared_files = set(task_coordination.get('owned_shared_files') or [])
        shared_files.update(task_coordination.get('non_owned_shared_files') or [])
        for file_path in task.get('files') or []:
            if file_path and file_path in active_files:
                if file_path in shared_files:
                    shared_overlap_files.append(file_path)
                else:
                    blocked_overlap_files.append(file_path)

    reasons: List[str] = []
    score = float(score_config.get('status_weight', {}).get(status, 0))
    reasons.append('status {0}'.format(status))

    if not claim:
        score += float(score_config.get('unclaimed_bonus', 0))
        reasons.append('unclaimed bonus')
        if status == 'now':
            score += float(score_config.get('now_without_claim_bonus', 0))
            reasons.append('now without claim bonus')
    if claim and claim.get('stale'):
        score += float(score_config.get('stale_claim_bonus', 0))
        reasons.append('stale claim bonus')

    if blocked_overlap_files:
        penalty = float(score_config.get('overlap_penalty', 0)) * len(blocked_overlap_files)
        score -= penalty
        reasons.append('overlap penalty')
    if shared_overlap_files:
        penalty = float(score_config.get('shared_overlap_penalty', 0)) * len(shared_overlap_files)
        score -= penalty
        reasons.append('shared overlap penalty')

    priority_value = 0
    try:
        priority_value = int(task.get('priority') or 0)
    except (TypeError, ValueError):
        priority_value = 0
    if priority_value:
        score += priority_value * float(score_config.get('priority_weight', 0))
        reasons.append('priority weight')

    if task.get('title') == 'UNDEFINED':
        score -= float(score_config.get('missing_title_penalty', 0))
        reasons.append('missing title penalty')

    if not (task.get('files') or []):
        score -= float(score_config.get('missing_files_penalty', 0))
        reasons.append('missing files penalty')

    if status == 'blocked' and not task.get('reason'):
        score -= float(score_config.get('blocked_missing_reason_penalty', 0))
        reasons.append('blocked missing reason penalty')

    updated = parse_ts(task.get('updated'))
    if updated:
        age_min = max(0.0, (now - updated).total_seconds() / 60.0)
        age_bonus = min(
            float(score_config.get('max_age_bonus', 0)),
            age_min * float(score_config.get('age_minutes_weight', 0)),
        )
        if age_bonus:
            score += age_bonus
            reasons.append('age bonus')

    return {
        'task_id': task['id'],
        'score': round(score, 2),
        'reasons': reasons,
        'stale': bool(claim and claim.get('stale')),
        'overlap': blocked_overlap_files + shared_overlap_files,
        'blocked_overlap': blocked_overlap_files,
        'shared_overlap': shared_overlap_files,
        'status': status,
    }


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


def _shared_worktree_claim_warnings(
    claims: Dict[str, Dict[str, Any]],
) -> Tuple[List[str], List[str]]:
    warnings: List[str] = []
    suggestions: List[str] = []
    active_claims = [claim for claim in claims.values() if not claim.get('stale')]
    for claim in active_claims:
        checkout_kind = _claim_field(claim, 'checkout_kind', 'checkout_role')
        if checkout_kind == 'primary':
            warnings.append(
                'Task {0} is claimed from the primary checkout.'.format(
                    claim.get('task_id') or 'unknown-task'
                )
            )
            suggestions.append(
                'Move {0} into its linked task worktree before continuing.'.format(
                    claim.get('task_id') or 'that task'
                )
            )
        task_branch = str(claim.get('task_branch') or '').strip()
        checkout_branch = _claim_field(claim, 'checkout_branch', 'branch')
        if task_branch and checkout_branch and task_branch != checkout_branch:
            warnings.append(
                'Task {0} claim branch drifted: expected {1}, current {2}.'.format(
                    claim.get('task_id') or 'unknown-task',
                    task_branch,
                    checkout_branch,
                )
            )
    seen_roots: List[str] = []
    for claim in active_claims:
        root = _claim_field(claim, 'checkout_root', 'worktree_root')
        if not root or root in seen_roots:
            continue
        seen_roots.append(root)
        colliding = [
            item
            for item in active_claims
            if same_worktree_root(root, _claim_field(item, 'checkout_root', 'worktree_root'))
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
        warnings.append('Active claims share one worktree: {0}.'.format(preview))
        suggestions.append('Split those tasks into separate linked worktrees.')
    return warnings, suggestions


def _claim_field(claim: Dict[str, Any], *keys: str) -> str:
    for key in keys:
        token = str(claim.get(key) or '').strip()
        if token:
            return token
    return ''
