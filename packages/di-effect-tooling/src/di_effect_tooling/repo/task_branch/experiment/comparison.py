"""Experiment-lane comparison reports.

Responsibility: build a bounded comparison matrix from experiment candidate status facts.
Usage: import from task-branch CLI surfaces after candidate proof evidence has been retained.
Boundary: read-only matrix projection only; no branch, worktree, OpenSpec, or evidence mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_tooling.repo.task_branch.experiment.status import build_experiment_lane_status
from di_effect_tooling.repo.task_branch.experiment.status import experiment_comparison_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import experiment_status_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import normalize_experiment_slug

# ============================================================================
# Types and Constants
# ============================================================================

EXPERIMENT_LANE_COMPARISON_SCHEMA_VERSION = 'di-effect.experiment-lane-comparison.v1'
_MIN_COMPARABLE_CANDIDATES = 2

# ============================================================================
# Public API
# ============================================================================


def build_experiment_lane_comparison(
    primary_root: Path,
    *,
    experiment_slug: str = '',
    winner_candidate: str = '',
    max_candidates: int = -1,
    max_evidence_refs_per_candidate: int = 12,
) -> Mapping[str, object]:
    """Build a read-only comparison matrix for one experiment lane."""
    status = build_experiment_lane_status(
        primary_root,
        experiment_slug=experiment_slug,
        max_candidates=max_candidates,
        max_evidence_refs_per_candidate=max_evidence_refs_per_candidate,
    )
    slug = normalize_experiment_slug(str(status.get('experiment_slug') or experiment_slug))
    winner = str(winner_candidate or '').strip()
    candidates = tuple(_mapping(item) for item in _sequence(status.get('candidates')))
    rows = tuple(_matrix_row(candidate, winner_candidate=winner) for candidate in candidates)
    gates = _comparison_gates(rows, winner_candidate=winner)
    return {
        'schema_version': EXPERIMENT_LANE_COMPARISON_SCHEMA_VERSION,
        'experiment_slug': slug,
        'primary_root': status.get('primary_root') or '',
        'status_schema_version': status.get('schema_version') or '',
        'status_report_ref': experiment_status_report_ref(slug),
        'comparison_report_ref': experiment_comparison_report_ref(slug),
        'winner_candidate': winner,
        'candidate_count': len(rows),
        'matrix': {
            'columns': (
                'candidate',
                'branch',
                'head',
                'worktree_state',
                'evidence_state',
                'policy_state',
                'selection_state',
                'recommended_action',
            ),
            'rows': rows,
        },
        'summary': {
            'status_counts': _counts(str(row.get('status') or '') for row in rows),
            'evidence_state_counts': _counts(str(row.get('evidence_state') or '') for row in rows),
            'policy_gap_count': sum(1 for row in rows if _sequence(row.get('policy_gaps'))),
            'ready_count': sum(1 for row in rows if row.get('status') == 'ready'),
            'candidate_count': len(rows),
        },
        'gates': gates,
        'overall_status': _overall_status(gates),
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_control_plane': False,
            'chooses_winner': False,
            'requires_retained_evidence': True,
            'chat_only_summary_sufficient': False,
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _matrix_row(
    candidate: Mapping[str, object],
    *,
    winner_candidate: str,
) -> Mapping[str, object]:
    candidate_name = str(candidate.get('candidate') or '')
    policy_gaps = tuple(str(item) for item in _sequence(candidate.get('policy_gaps')))
    evidence_refs = tuple(str(item) for item in _sequence(candidate.get('evidence_refs')))
    selection_state = _selection_state(candidate_name, winner_candidate=winner_candidate)
    return {
        'candidate': candidate_name,
        'branch': candidate.get('branch') or '',
        'head': candidate.get('head') or '',
        'worktree_state': candidate.get('worktree_state') or 'missing',
        'evidence_state': candidate.get('evidence_state') or 'missing',
        'evidence_refs': evidence_refs,
        'evidence_ref_count': len(evidence_refs),
        'policy_state': 'gap' if policy_gaps else 'clear',
        'policy_gaps': policy_gaps,
        'status': candidate.get('status') or 'unknown',
        'selection_state': selection_state,
        'recommended_action': candidate.get('recommended_action') or '',
    }


def _selection_state(candidate_name: str, *, winner_candidate: str) -> str:
    if not winner_candidate:
        return 'undecided'
    if candidate_name == winner_candidate:
        return 'selected'
    return 'not_selected_needs_disposition'


def _comparison_gates(
    rows: Sequence[Mapping[str, object]],
    *,
    winner_candidate: str,
) -> Mapping[str, object]:
    candidate_names = tuple(str(row.get('candidate') or '') for row in rows)
    selected_rows = tuple(
        row for row in rows if str(row.get('candidate') or '') == winner_candidate
    )
    evidence_complete = (
        all(row.get('evidence_state') == 'present' for row in rows) if rows else False
    )
    remote_policy_clear = all(not _sequence(row.get('policy_gaps')) for row in rows)
    winner_selected = bool(winner_candidate)
    winner_found = bool(selected_rows) if winner_candidate else False
    winner_has_evidence = bool(
        selected_rows and selected_rows[0].get('evidence_state') == 'present'
    )
    losing_dispositions_needed = tuple(
        str(row.get('candidate') or '')
        for row in rows
        if winner_candidate and str(row.get('candidate') or '') != winner_candidate
    )
    return {
        'candidate_count_at_least_two': len(rows) >= _MIN_COMPARABLE_CANDIDATES,
        'candidate_names': candidate_names,
        'evidence_complete': evidence_complete,
        'remote_policy_clear': remote_policy_clear,
        'winner_selected': winner_selected,
        'winner_found': winner_found,
        'winner_has_evidence': winner_has_evidence,
        'losing_dispositions_needed': losing_dispositions_needed,
        'ready_for_decision_record': bool(
            len(rows) >= _MIN_COMPARABLE_CANDIDATES
            and evidence_complete
            and remote_policy_clear
            and (not winner_selected or (winner_found and winner_has_evidence))
        ),
    }


def _overall_status(gates: Mapping[str, object]) -> str:
    if not gates.get('remote_policy_clear'):
        return 'policy_gap'
    if not gates.get('candidate_count_at_least_two'):
        return 'needs_candidates'
    if not gates.get('evidence_complete'):
        return 'needs_evidence'
    if gates.get('winner_selected') and not gates.get('winner_found'):
        return 'winner_not_found'
    if gates.get('winner_selected') and not gates.get('winner_has_evidence'):
        return 'winner_missing_evidence'
    return 'ready_for_decision'


def _counts(values: Iterable[str]) -> Mapping[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = value or 'unknown'
        counts[key] = counts.get(key, 0) + 1
    return {key: counts[key] for key in sorted(counts)}


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()
