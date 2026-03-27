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
from typing import TypedDict

from di_effect_cli.agents.core.time import parse_ts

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
    warnings: List[str] = []
    suggestions: List[str] = []
    file_map: Dict[str, List[str]] = {}
    for task in sorted(tasks.values(), key=lambda item: str(item.get('id', ''))):
        task_id = task['id']
        status = task.get('status')
        title = task.get('title')
        claim = claims.get(task_id)
        if title == 'UNDEFINED':
            warnings.append('Task {0} has no title.'.format(task_id))
        if status == 'now' and not claim:
            warnings.append('Task {0} is in now without a claim.'.format(task_id))
            suggestions.append('Claim {0} (now without claim).'.format(task_id))
        if status == 'blocked' and not task.get('reason'):
            warnings.append('Task {0} is blocked without a reason.'.format(task_id))
        if claim and status != 'now':
            warnings.append('Task {0} has a claim but status is {1}.'.format(task_id, status))
        if status == 'next' and not claim:
            suggestions.append('Claim {0} (next unclaimed).'.format(task_id))
        if status != 'done':
            for file_path in task.get('files') or []:
                if not file_path:
                    continue
                file_map.setdefault(file_path, []).append(task_id)
    for task_id, claim in sorted(claims.items(), key=lambda item: item[0]):
        if claim.get('stale'):
            warnings.append('Claim for {0} is stale (agent: {1}).'.format(task_id, claim['agent']))
            suggestions.append('Take over stale claim {0} with --force.'.format(task_id))
        if task_id not in tasks:
            warnings.append('Claim {0} has no matching task.'.format(task_id))
    for file_path, task_ids in sorted(file_map.items()):
        if len(task_ids) > 1:
            warnings.append(
                'File overlap {0} in tasks: {1}.'.format(
                    file_path,
                    ', '.join(task_ids),
                )
            )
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
        scored = _score_task(
            task=task,
            claim=claims.get(task['id']),
            include_stale=include_stale,
            avoid_overlap=avoid_overlap,
            active_files=active_files,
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

    overlap_files: List[str] = []
    if avoid_overlap:
        for file_path in task.get('files') or []:
            if file_path and file_path in active_files:
                overlap_files.append(file_path)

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

    if overlap_files:
        penalty = float(score_config.get('overlap_penalty', 0)) * len(overlap_files)
        score -= penalty
        reasons.append('overlap penalty')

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
        'overlap': overlap_files,
        'status': status,
    }
