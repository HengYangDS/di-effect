"""Experiment-lane closure audit reports.

Responsibility: summarize lane-level policy, evidence, winner, and loser-disposition readiness.
Usage: import from task-branch CLI surfaces before absorbing or closing an experiment lane.
Boundary: read-only local status and disposition artifact projection; no branch or worktree
mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.artifact_defaults import EXPERIMENTS_ARTIFACTS_ROOT
from di_effect_tooling.repo.task_branch.experiment.status import build_experiment_lane_status
from di_effect_tooling.repo.task_branch.experiment.status import normalize_experiment_slug

# ============================================================================
# Types and Constants
# ============================================================================

EXPERIMENT_LANE_AUDIT_SCHEMA_VERSION = 'di-effect.experiment-lane-audit.v1'
EXPERIMENT_CANDIDATE_DISPOSITION_SCHEMA_VERSION = 'di-effect.experiment-candidate-disposition.v1'
ALLOWED_CANDIDATE_DISPOSITIONS = ('rejected', 'superseded', 'deferred')

# ============================================================================
# Public API
# ============================================================================


def build_experiment_lane_audit(
    primary_root: Path,
    *,
    experiment_slug: str = '',
    winner_candidate: str = '',
    max_candidates: int = -1,
) -> Mapping[str, object]:
    """Build a read-only closure audit for one experiment lane."""
    status = build_experiment_lane_status(
        primary_root,
        experiment_slug=experiment_slug,
        max_candidates=max_candidates,
        max_evidence_refs_per_candidate=-1,
    )
    slug = normalize_experiment_slug(str(status.get('experiment_slug') or experiment_slug))
    winner = _optional_candidate_name(winner_candidate)
    rows = tuple(
        _audit_row(
            primary_root,
            slug=slug,
            candidate=_mapping(candidate),
            winner_candidate=winner,
        )
        for candidate in _sequence(status.get('candidates'))
    )
    gates = _audit_gates(rows, winner_candidate=winner)
    return {
        'schema_version': EXPERIMENT_LANE_AUDIT_SCHEMA_VERSION,
        'experiment_slug': slug,
        'primary_root': status.get('primary_root') or '',
        'status_schema_version': status.get('schema_version') or '',
        'audit_report_ref': experiment_audit_report_ref(slug),
        'winner_candidate': winner,
        'candidate_count': len(rows),
        'summary': _summary(rows),
        'gates': gates,
        'overall_status': _overall_status(gates),
        'rows': rows,
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_control_plane': False,
            'candidate_branches_local_only': True,
            'remote_candidate_publication_allowed': False,
            'losing_candidate_disposition_required_after_winner_selection': True,
        },
    }


def experiment_audit_report_ref(experiment_slug: str) -> str:
    """Return the default audit report path for one experiment slug."""
    slug = normalize_experiment_slug(experiment_slug)
    return f'{EXPERIMENTS_ARTIFACTS_ROOT}/{slug}/audit.json'


def experiment_candidate_disposition_ref(experiment_slug: str, candidate: str) -> str:
    """Return the canonical disposition path for one candidate."""
    slug = normalize_experiment_slug(experiment_slug)
    candidate_name = normalize_experiment_slug(candidate)
    return f'{EXPERIMENTS_ARTIFACTS_ROOT}/{slug}/dispositions/{candidate_name}.json'


# ============================================================================
# Private Helpers
# ============================================================================


def _audit_row(
    primary_root: Path,
    *,
    slug: str,
    candidate: Mapping[str, object],
    winner_candidate: str,
) -> Mapping[str, object]:
    candidate_name = str(candidate.get('candidate') or '')
    evidence_refs = _text_tuple(candidate.get('evidence_refs'))
    policy_gaps = _text_tuple(candidate.get('policy_gaps'))
    disposition = _load_disposition_state(
        primary_root,
        experiment_slug=slug,
        candidate=candidate_name,
    )
    selection_state = _selection_state(candidate_name, winner_candidate=winner_candidate)
    issue_codes = _issue_codes(
        candidate=candidate,
        evidence_refs=evidence_refs,
        policy_gaps=policy_gaps,
        disposition=disposition,
        selection_state=selection_state,
        winner_candidate=winner_candidate,
    )
    return {
        'candidate': candidate_name,
        'branch': candidate.get('branch') or '',
        'head': candidate.get('head') or '',
        'status': candidate.get('status') or 'unknown',
        'worktree_state': candidate.get('worktree_state') or 'missing',
        'evidence_state': candidate.get('evidence_state') or 'missing',
        'evidence_ref_count': len(evidence_refs),
        'evidence_refs': evidence_refs,
        'policy_gaps': policy_gaps,
        'remote_publication_violation': bool(candidate.get('remote_publication_violation')),
        'selection_state': selection_state,
        'disposition': disposition,
        'issue_codes': issue_codes,
        'recommended_action': _recommended_action(
            issue_codes,
            selection_state=selection_state,
            candidate_action=str(candidate.get('recommended_action') or ''),
        ),
    }


def _load_disposition_state(
    primary_root: Path,
    *,
    experiment_slug: str,
    candidate: str,
) -> Mapping[str, object]:
    ref = experiment_candidate_disposition_ref(experiment_slug, candidate)
    path = primary_root / ref
    if not path.is_file():
        return {
            'ref': ref,
            'present': False,
            'valid': False,
            'state': 'missing',
            'disposition': '',
            'reason_present': False,
            'evidence_ref_count': 0,
            'errors': (),
        }
    try:
        payload = load_json_mapping(path)
    except (OSError, TypeError, ValueError) as exc:
        return {
            'ref': ref,
            'present': True,
            'valid': False,
            'state': 'invalid',
            'disposition': '',
            'reason_present': False,
            'evidence_ref_count': 0,
            'errors': (f'invalid_disposition_json:{exc.__class__.__name__}',),
        }
    errors = _disposition_errors(payload, candidate=candidate)
    evidence_refs = _text_tuple(payload.get('evidence_refs'))
    return {
        'ref': ref,
        'present': True,
        'valid': not errors,
        'state': 'present' if not errors else 'invalid',
        'schema_version': str(payload.get('schema_version') or ''),
        'disposition': str(payload.get('disposition') or ''),
        'reason_present': bool(str(payload.get('reason') or '').strip()),
        'evidence_ref_count': len(evidence_refs),
        'evidence_refs': evidence_refs,
        'errors': errors,
    }


def _disposition_errors(
    payload: Mapping[str, object],
    *,
    candidate: str,
) -> tuple[str, ...]:
    errors = []
    if str(payload.get('schema_version') or '') != EXPERIMENT_CANDIDATE_DISPOSITION_SCHEMA_VERSION:
        errors.append('disposition_schema_mismatch')
    if str(payload.get('candidate') or '') != candidate:
        errors.append('disposition_candidate_mismatch')
    if str(payload.get('disposition') or '') not in ALLOWED_CANDIDATE_DISPOSITIONS:
        errors.append('disposition_value_invalid')
    if not str(payload.get('reason') or '').strip():
        errors.append('disposition_reason_missing')
    if not _text_tuple(payload.get('evidence_refs')):
        errors.append('disposition_evidence_refs_missing')
    return tuple(errors)


def _selection_state(candidate_name: str, *, winner_candidate: str) -> str:
    if not winner_candidate:
        return 'undecided'
    if candidate_name == winner_candidate:
        return 'selected'
    return 'not_selected'


def _issue_codes(
    *,
    candidate: Mapping[str, object],
    evidence_refs: Sequence[str],
    policy_gaps: Sequence[str],
    disposition: Mapping[str, object],
    selection_state: str,
    winner_candidate: str,
) -> tuple[str, ...]:
    issues = list(policy_gaps)
    if bool(candidate.get('remote_publication_violation')):
        issues.append('remote_candidate_publication_violation')
    if not evidence_refs:
        issues.append('retained_evidence_missing')
    if winner_candidate and selection_state == 'not_selected':
        if not bool(disposition.get('present')):
            issues.append('losing_candidate_disposition_missing')
        elif not bool(disposition.get('valid')):
            issues.append('losing_candidate_disposition_invalid')
    return tuple(dict.fromkeys(issues))


def _recommended_action(
    issue_codes: Sequence[str],
    *,
    selection_state: str,
    candidate_action: str,
) -> str:
    issues = set(issue_codes)
    if (
        'remote_candidate_branch_published' in issues
        or 'remote_candidate_publication_violation' in issues
    ):
        return 'remove_remote_candidate_ref_before_closeout'
    if 'retained_evidence_missing' in issues:
        return 'run_candidate_proofs_and_store_evidence'
    if 'losing_candidate_disposition_missing' in issues:
        return 'record_losing_candidate_disposition'
    if 'losing_candidate_disposition_invalid' in issues:
        return 'repair_losing_candidate_disposition'
    if selection_state == 'undecided':
        return 'select_winner_after_comparison'
    return candidate_action or 'ready'


def _audit_gates(
    rows: Sequence[Mapping[str, object]],
    *,
    winner_candidate: str,
) -> Mapping[str, object]:
    candidate_names = tuple(str(row.get('candidate') or '') for row in rows)
    selected_rows = tuple(row for row in rows if row.get('candidate') == winner_candidate)
    remote_policy_clear = not any(
        _has_issue(row, 'remote_candidate_branch_published')
        or _has_issue(row, 'remote_candidate_publication_violation')
        for row in rows
    )
    evidence_complete = (
        all(row.get('evidence_state') == 'present' for row in rows) if rows else False
    )
    losing_rows = tuple(
        row for row in rows if winner_candidate and row.get('candidate') != winner_candidate
    )
    missing_dispositions = tuple(
        str(row.get('candidate') or '')
        for row in losing_rows
        if _has_issue(row, 'losing_candidate_disposition_missing')
    )
    invalid_dispositions = tuple(
        str(row.get('candidate') or '')
        for row in losing_rows
        if _has_issue(row, 'losing_candidate_disposition_invalid')
    )
    return {
        'candidate_names': candidate_names,
        'candidate_count_at_least_one': bool(rows),
        'remote_policy_clear': remote_policy_clear,
        'evidence_complete': evidence_complete,
        'winner_selected': bool(winner_candidate),
        'winner_found': bool(selected_rows) if winner_candidate else False,
        'losing_dispositions_complete': bool(winner_candidate)
        and not missing_dispositions
        and not invalid_dispositions,
        'missing_losing_dispositions': missing_dispositions,
        'invalid_losing_dispositions': invalid_dispositions,
        'ready_for_winner_absorption': bool(
            rows
            and remote_policy_clear
            and evidence_complete
            and winner_candidate
            and selected_rows
            and not missing_dispositions
            and not invalid_dispositions
        ),
    }


def _overall_status(gates: Mapping[str, object]) -> str:
    if not gates.get('candidate_count_at_least_one'):
        return 'needs_candidates'
    if not gates.get('remote_policy_clear'):
        return 'policy_gap'
    if not gates.get('evidence_complete'):
        return 'needs_evidence'
    if not gates.get('winner_selected'):
        return 'needs_winner'
    if not gates.get('winner_found'):
        return 'winner_not_found'
    if not gates.get('losing_dispositions_complete'):
        return 'needs_disposition'
    return 'ready_for_winner_absorption'


def _summary(rows: Sequence[Mapping[str, object]]) -> Mapping[str, int]:
    return {
        'candidate_count': len(rows),
        'remote_publication_violation_count': sum(
            1 for row in rows if _has_issue(row, 'remote_candidate_publication_violation')
        ),
        'missing_evidence_count': sum(
            1 for row in rows if _has_issue(row, 'retained_evidence_missing')
        ),
        'missing_disposition_count': sum(
            1 for row in rows if _has_issue(row, 'losing_candidate_disposition_missing')
        ),
        'invalid_disposition_count': sum(
            1 for row in rows if _has_issue(row, 'losing_candidate_disposition_invalid')
        ),
        'issue_count': sum(len(_text_tuple(row.get('issue_codes'))) for row in rows),
    }


def _has_issue(row: Mapping[str, object], issue_code: str) -> bool:
    return issue_code in _text_tuple(row.get('issue_codes'))


def _optional_candidate_name(value: str) -> str:
    text = str(value or '').strip()
    return normalize_experiment_slug(text) if text else ''


def _text_tuple(value: object) -> tuple[str, ...]:
    return tuple(str(item) for item in _sequence(value) if str(item or '').strip())


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}
