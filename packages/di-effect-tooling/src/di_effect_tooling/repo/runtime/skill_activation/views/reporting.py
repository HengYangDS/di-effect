"""Skill-activation reporting helpers.

Responsibility: render stable operator-facing summary lines from one activation payload.
Usage: import from early routing checks and downstream governance summaries.
Boundary: presentation only; contract loading and manifest I/O stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.tokens.sequences.text import text_values
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.runtime.skill_activation.policy.obligations import (
    collect_activation_obligations,
)
from di_effect_tooling.runtime.shape import int_value

from .projection import activation_skill_names

# ============================================================================
# Public API
# ============================================================================


def activation_summary_lines(
    payload: Mapping[str, object],
    *,
    activation_source: Optional[str] = None,
) -> List[str]:
    """Return stable human-readable summary lines for one activation payload."""
    lines: List[str] = []
    if activation_source is not None:
        token = text_token(activation_source) or 'resolved_paths'
        lines.append(f'Skill activation: {token}')
    lines.append(f'Active skills: {_join_values(list(activation_skill_names(payload)))}')
    lines.append(f'Unmatched activation paths: {_unmatched_path_count(payload)}')
    obligations = collect_activation_obligations(payload)
    lines.append('Skill pre-reads: {}'.format(_join_values(obligations.get('pre_reads'))))
    lines.append('Skill in-flight rules: {}'.format(_join_values(obligations.get('during_rules'))))
    lines.append('Skill post-checks: {}'.format(_join_values(obligations.get('post_checks'))))
    lines.append(
        'Skill broadcast targets: {}'.format(_join_values(obligations.get('broadcast_targets')))
    )
    lines.append(
        'Skill closure artifacts: {}'.format(_join_values(obligations.get('closure_artifacts')))
    )
    return lines


def activation_brief_summary_lines(
    payload: Mapping[str, object],
    *,
    activation_source: Optional[str] = None,
    detail_hint: Optional[str] = None,
    max_skill_names: int = 8,
) -> List[str]:
    """Return bounded operator-facing summary lines for one activation payload."""
    lines: List[str] = []
    if activation_source is not None:
        token = text_token(activation_source) or 'resolved_paths'
        lines.append(f'Skill activation: {token}')
    summary = _summary(payload)
    skill_names = list(activation_skill_names(payload))
    skill_count = max(int_value(summary.get('skill_count'), default=0), len(skill_names))
    path_count = int_value(summary.get('path_count'), default=_path_count(payload))
    unmatched_count = int_value(
        summary.get('unmatched_path_count'),
        default=_unmatched_path_count(payload),
    )
    matched_count = int_value(
        summary.get('matched_path_count'),
        default=max(path_count - unmatched_count, 0),
    )
    lines.append(
        f'Skill activation scope: paths={path_count}, matched={matched_count}, '
        f'unmatched={unmatched_count}'
    )
    limited_skill_names = _join_limited_values(skill_names, max_items=max_skill_names)
    lines.append(f'Active skills ({skill_count}): {limited_skill_names}')
    obligations = collect_activation_obligations(payload)
    lines.append(
        'Skill obligations: pre_reads={}, in_flight_rules={}, post_checks={}, broadcast_targets={}, closure_artifacts={}'.format(
            len(obligations.get('pre_reads', [])),
            len(obligations.get('during_rules', [])),
            len(obligations.get('post_checks', [])),
            len(obligations.get('broadcast_targets', [])),
            len(obligations.get('closure_artifacts', [])),
        )
    )
    hint = text_token(detail_hint)
    if hint:
        lines.append(f'Skill activation details: {hint}')
    return lines


# ============================================================================
# Private Helpers
# ============================================================================


def _summary(payload: Mapping[str, object]) -> Mapping[str, object]:
    summary = payload.get('summary')
    if not isinstance(summary, Mapping):
        return {}
    return {str(key): value for key, value in summary.items()}


def _path_count(payload: Mapping[str, object]) -> int:
    paths = payload.get('paths')
    return len(paths) if isinstance(paths, list) else 0


def _unmatched_path_count(payload: Mapping[str, object]) -> int:
    unmatched_paths = payload.get('unmatched_paths')
    return len(unmatched_paths) if isinstance(unmatched_paths, list) else 0


def _join_values(values: object) -> str:
    if not isinstance(values, list) or not values:
        return 'none'
    normalized = text_values(values)
    return ', '.join(normalized) if normalized else 'none'


def _join_limited_values(values: List[str], *, max_items: int) -> str:
    normalized = text_values(values)
    if not normalized:
        return 'none'
    limit = max(int(max_items), 1)
    if len(normalized) <= limit:
        return ', '.join(normalized)
    remainder = len(normalized) - limit
    return '{}, ... (+{} more)'.format(', '.join(normalized[:limit]), remainder)
