"""Agent harness surface-map row-content validation.

Responsibility: validate auditable row content in the harness surface map.
Usage: imported by the package-owned surface-map doctor.
Boundary: pure local validation only; no remote fetches or runtime state writes.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import cast

from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.artifact_refs import (
    collect_map_or_artifact_ref_issue,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.artifact_refs import (
    collect_repo_artifact_ref_issue,
)

# ============================================================================
# Types and Constants
# ============================================================================

_ISO_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_REQUIRED_CONSTRAINT_IDS = frozenset(
    {
        'best-practice-research',
        'current-repo-grounding',
        'tao-first-principles',
        'creative-destructive-design',
        'named-harness-analogues',
        'implementation-and-closeout',
    }
)
_REQUIRED_COMPLETENESS_TEST_IDS = frozenset(
    {
        'not-one-surface',
        'authority-not-flattened',
        'prior-claim-bounded',
        'repo-change-bounded',
    }
)
_REQUIRED_COVERAGE_FINDING_IDS = frozenset(
    {
        'coverage-wide-harness',
        'gap-no-single-harness-map',
        'next-chronicle-claim-binding',
        'next-harness-doctor',
        'gap-no-test-first-feedback-loop',
    }
)
_REQUIRED_MAINTENANCE_QUESTION_IDS = frozenset(
    {
        'status-report-artifact-posture',
        'strong-claim-chronicle-evidence',
        'generated-map-source',
    }
)
_VALID_MAINTENANCE_QUESTION_STATUSES = frozenset({'decided', 'deferred', 'unresolved'})
_VALID_MAINTENANCE_REVIEW_CADENCES = frozenset(
    {'on-closeout-claim', 'on-contract-change', 'on-trigger'}
)
_REQUIRED_REVIEW_TRIGGER_IDS = frozenset(
    {
        'new-harness-surface',
        'harness-improvement-claim',
        'completion-defect-recurrence',
        'dirty-handoff-worktree-residue',
    }
)
_REQUIRED_FEEDBACK_LOOP_IDS = frozenset({'test-first-feedback-loop'})

# ============================================================================
# Public API
# ============================================================================


def collect_top_level_date_issues(
    payload: Mapping[str, object],
    issues: list[str],
    *,
    map_rel_path: Path,
) -> None:
    """Append top-level date validation issues for one harness map payload."""
    if _parse_iso_date(_string(payload.get('last_updated'))) is None:
        issues.append(f'{map_rel_path.as_posix()}: last_updated must use YYYY-MM-DD')


def collect_conversation_constraint_issues(
    root: Path,
    payload: Mapping[str, object],
    issues: list[str],
    *,
    map_rel_path: Path,
) -> None:
    """Append conversation-constraint row-content validation issues."""
    rows = _mapping_list(payload.get('conversation_constraints'))
    if not rows:
        issues.append(
            f'{map_rel_path.as_posix()}: conversation_constraints must be a non-empty list'
        )
        return
    ids = tuple(_string(item.get('id')) for item in rows)
    _collect_required_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='conversation_constraints',
        actual_ids=ids,
        required_ids=_REQUIRED_CONSTRAINT_IDS,
    )
    _collect_duplicate_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='conversation_constraints',
        actual_ids=ids,
    )
    for item in rows:
        constraint_id = _string(item.get('id')) or '<missing-id>'
        prefix = f'{map_rel_path.as_posix()}: conversation_constraints[{constraint_id}]'
        _collect_required_text_field_issues(item, issues, prefix=prefix, fields=('constraint',))
        _collect_proof_ref_issues(root, payload, item, issues, prefix=prefix)
        covered_by = _string_tuple(item.get('covered_by'))
        if not covered_by:
            issues.append(f'{prefix}.covered_by must be a non-empty list')
            continue
        for raw_ref in covered_by:
            _collect_covered_by_ref_issue(root, payload, raw_ref, prefix, issues)


def collect_completeness_test_issues(
    root: Path,
    payload: Mapping[str, object],
    issues: list[str],
    *,
    map_rel_path: Path,
) -> None:
    """Append completeness-test row-content validation issues."""
    tests = _mapping_list(payload.get('completeness_tests'))
    if not tests:
        issues.append(f'{map_rel_path.as_posix()}: completeness_tests must be a non-empty list')
        return
    ids = tuple(_string(item.get('id')) for item in tests)
    _collect_required_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='completeness_tests',
        actual_ids=ids,
        required_ids=_REQUIRED_COMPLETENESS_TEST_IDS,
    )
    _collect_duplicate_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='completeness_tests',
        actual_ids=ids,
    )
    for item in tests:
        test_id = _string(item.get('id')) or '<missing-id>'
        prefix = f'{map_rel_path.as_posix()}: completeness_tests[{test_id}]'
        _collect_required_text_field_issues(item, issues, prefix=prefix, fields=('question',))
        answer = _string(item.get('expected_answer'))
        if not answer:
            issues.append(f'{prefix}.expected_answer must be non-empty')
        elif not answer.startswith('No.'):
            issues.append(f'{prefix}.expected_answer must start with "No."')
        _collect_proof_ref_issues(root, payload, item, issues, prefix=prefix)


def collect_coverage_finding_issues(
    root: Path,
    payload: Mapping[str, object],
    issues: list[str],
    *,
    map_rel_path: Path,
) -> None:
    """Append coverage-finding row-content validation issues."""
    rows = _mapping_list(payload.get('coverage_findings'))
    if not rows:
        issues.append(f'{map_rel_path.as_posix()}: coverage_findings must be a non-empty list')
        return
    ids = tuple(_string(item.get('id')) for item in rows)
    _collect_required_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='coverage_findings',
        actual_ids=ids,
        required_ids=_REQUIRED_COVERAGE_FINDING_IDS,
    )
    _collect_duplicate_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='coverage_findings',
        actual_ids=ids,
    )
    for item in rows:
        finding_id = _string(item.get('id')) or '<missing-id>'
        prefix = f'{map_rel_path.as_posix()}: coverage_findings[{finding_id}]'
        _collect_required_text_field_issues(
            item, issues, prefix=prefix, fields=('finding', 'status')
        )
        _collect_proof_ref_issues(root, payload, item, issues, prefix=prefix)


def collect_maintenance_question_issues(
    root: Path,
    payload: Mapping[str, object],
    issues: list[str],
    *,
    map_rel_path: Path,
) -> None:
    """Append maintenance-question row-content validation issues."""
    rows = _mapping_list(payload.get('maintenance_questions'))
    if not rows:
        issues.append(f'{map_rel_path.as_posix()}: maintenance_questions must be a non-empty list')
        return
    ids = tuple(_string(item.get('id')) for item in rows)
    _collect_required_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='maintenance_questions',
        actual_ids=ids,
        required_ids=_REQUIRED_MAINTENANCE_QUESTION_IDS,
    )
    _collect_duplicate_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='maintenance_questions',
        actual_ids=ids,
    )
    surface_family_ids = _surface_family_ids(payload)
    review_trigger_ids = _review_trigger_ids(payload)
    last_updated = _parse_iso_date(_string(payload.get('last_updated')))
    for item in rows:
        question_id = _string(item.get('id')) or '<missing-id>'
        prefix = f'{map_rel_path.as_posix()}: maintenance_questions[{question_id}]'
        _collect_required_text_field_issues(
            item,
            issues,
            prefix=prefix,
            fields=('question', 'decision_surface', 'rationale'),
        )
        owner_surface = _string(item.get('owner_surface'))
        if owner_surface not in surface_family_ids:
            issues.append(f'{prefix}.owner_surface must reference a declared surface family')
        status = _string(item.get('status'))
        if status not in _VALID_MAINTENANCE_QUESTION_STATUSES:
            issues.append(
                f'{prefix}.status must be one of {sorted(_VALID_MAINTENANCE_QUESTION_STATUSES)!r}'
            )
        opened_date = _string(item.get('opened_date'))
        parsed_opened_date = _parse_iso_date(opened_date)
        if parsed_opened_date is None:
            issues.append(f'{prefix}.opened_date must use YYYY-MM-DD')
        elif last_updated is not None and parsed_opened_date > last_updated:
            issues.append(f'{prefix}.opened_date must not be later than last_updated')
        review_cadence = _string(item.get('review_cadence'))
        if review_cadence not in _VALID_MAINTENANCE_REVIEW_CADENCES:
            issues.append(
                f'{prefix}.review_cadence must be one of '
                f'{sorted(_VALID_MAINTENANCE_REVIEW_CADENCES)!r}'
            )
        if status == 'decided':
            _collect_decided_maintenance_question_issues(
                root,
                payload,
                item,
                issues,
                prefix=prefix,
                opened_date=parsed_opened_date,
                last_updated=last_updated,
            )
        if status == 'deferred':
            _collect_deferred_maintenance_question_issues(
                root,
                payload,
                item,
                issues,
                prefix=prefix,
                review_trigger_ids=review_trigger_ids,
            )


def collect_review_trigger_issues(
    root: Path,
    payload: Mapping[str, object],
    issues: list[str],
    *,
    map_rel_path: Path,
) -> None:
    """Append review-trigger row-content validation issues."""
    rows = _mapping_list(payload.get('review_triggers'))
    if not rows:
        issues.append(f'{map_rel_path.as_posix()}: review_triggers must be a non-empty list')
        return
    ids = tuple(_string(item.get('id')) for item in rows)
    _collect_required_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='review_triggers',
        actual_ids=ids,
        required_ids=_REQUIRED_REVIEW_TRIGGER_IDS,
    )
    _collect_duplicate_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='review_triggers',
        actual_ids=ids,
    )
    feedback_loop_ids = _feedback_loop_ids(payload)
    for item in rows:
        trigger_id = _string(item.get('id')) or '<missing-id>'
        prefix = f'{map_rel_path.as_posix()}: review_triggers[{trigger_id}]'
        _collect_required_text_field_issues(
            item,
            issues,
            prefix=prefix,
            fields=('trigger', 'required_action'),
        )
        owner_surface = _string(item.get('owner_surface'))
        if owner_surface not in _surface_family_ids(payload):
            issues.append(f'{prefix}.owner_surface must reference a declared surface family')
        _collect_feedback_loop_ref_issues(
            item,
            issues,
            feedback_loop_ids=feedback_loop_ids,
            prefix=prefix,
        )
        _collect_proof_ref_issues(root, payload, item, issues, prefix=prefix)


def collect_feedback_loop_issues(
    root: Path,
    payload: Mapping[str, object],
    issues: list[str],
    *,
    map_rel_path: Path,
) -> None:
    """Append feedback-loop row-content validation issues."""
    rows = _mapping_list(payload.get('feedback_loops'))
    if not rows:
        issues.append(f'{map_rel_path.as_posix()}: feedback_loops must be a non-empty list')
        return
    ids = tuple(_string(item.get('id')) for item in rows)
    _collect_required_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='feedback_loops',
        actual_ids=ids,
        required_ids=_REQUIRED_FEEDBACK_LOOP_IDS,
    )
    _collect_duplicate_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='feedback_loops',
        actual_ids=ids,
    )
    for item in rows:
        loop_id = _string(item.get('id')) or '<missing-id>'
        prefix = f'{map_rel_path.as_posix()}: feedback_loops[{loop_id}]'
        _collect_required_text_field_issues(
            item,
            issues,
            prefix=prefix,
            fields=('intent', 'failure_signal', 'implementation_response', 'refactor_signal'),
        )
        proof_refs = _string_tuple(item.get('proof_refs'))
        if not proof_refs:
            issues.append(f'{prefix}.proof_refs must be a non-empty list')
            continue
        for raw_ref in proof_refs:
            collect_repo_artifact_ref_issue(root, payload, raw_ref, prefix, 'proof_refs', issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_covered_by_ref_issue(
    root: Path,
    payload: Mapping[str, object],
    raw_ref: str,
    prefix: str,
    issues: list[str],
) -> None:
    collect_map_or_artifact_ref_issue(root, payload, raw_ref, prefix, 'covered_by', issues)


def _collect_proof_ref_issues(
    root: Path,
    payload: Mapping[str, object],
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
) -> None:
    proof_refs = _string_tuple(item.get('proof_refs'))
    if not proof_refs:
        issues.append(f'{prefix}.proof_refs must be a non-empty list')
        return
    for raw_ref in proof_refs:
        collect_repo_artifact_ref_issue(root, payload, raw_ref, prefix, 'proof_refs', issues)


def _collect_decided_maintenance_question_issues(
    root: Path,
    payload: Mapping[str, object],
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
    opened_date: date | None,
    last_updated: date | None,
) -> None:
    decision_date = _parse_iso_date(_string(item.get('decision_date')))
    if decision_date is None:
        issues.append(
            f'{prefix}.decision_date must use YYYY-MM-DD for decided maintenance questions'
        )
    else:
        if opened_date is not None and decision_date < opened_date:
            issues.append(f'{prefix}.decision_date must not be before opened_date')
        if last_updated is not None and decision_date > last_updated:
            issues.append(f'{prefix}.decision_date must not be later than last_updated')
    proof_refs = _string_tuple(item.get('proof_refs'))
    if not proof_refs:
        issues.append(f'{prefix}.proof_refs must be non-empty for decided maintenance questions')
        return
    for raw_ref in proof_refs:
        collect_repo_artifact_ref_issue(root, payload, raw_ref, prefix, 'proof_refs', issues)


def _collect_deferred_maintenance_question_issues(
    root: Path,
    payload: Mapping[str, object],
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
    review_trigger_ids: frozenset[str],
) -> None:
    if not _string(item.get('revisit_trigger')):
        issues.append(
            f'{prefix}.revisit_trigger must be non-empty for deferred maintenance questions'
        )
    review_trigger_refs = _string_tuple(item.get('review_trigger_refs'))
    if not review_trigger_refs:
        issues.append(
            f'{prefix}.review_trigger_refs must be non-empty for deferred maintenance questions'
        )
    for raw_ref in review_trigger_refs:
        if raw_ref not in review_trigger_ids:
            issues.append(
                f'{prefix}.review_trigger_refs references unknown review trigger: {raw_ref}'
            )
    proof_refs = _string_tuple(item.get('proof_refs'))
    if not proof_refs:
        issues.append(f'{prefix}.proof_refs must be non-empty for deferred maintenance questions')
        return
    for raw_ref in proof_refs:
        collect_repo_artifact_ref_issue(root, payload, raw_ref, prefix, 'proof_refs', issues)


def _collect_required_id_issues(
    issues: list[str],
    *,
    map_rel_path: Path,
    field: str,
    actual_ids: Sequence[str],
    required_ids: frozenset[str],
) -> None:
    missing = sorted(required_ids - set(actual_ids))
    if missing:
        issues.append(f'{map_rel_path.as_posix()}: {field} missing ids: {missing!r}')


def _collect_duplicate_id_issues(
    issues: list[str],
    *,
    map_rel_path: Path,
    field: str,
    actual_ids: Sequence[str],
) -> None:
    duplicates = sorted({item for item in actual_ids if actual_ids.count(item) > 1})
    if duplicates:
        issues.append(f'{map_rel_path.as_posix()}: {field} has duplicate ids: {duplicates!r}')


def _collect_required_text_field_issues(
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
    fields: tuple[str, ...],
) -> None:
    for field in fields:
        if not _string(item.get(field)):
            issues.append(f'{prefix}.{field} must be non-empty')


def _mapping_list(value: object) -> tuple[Mapping[str, object], ...]:
    if not isinstance(value, list):
        return ()
    return tuple(cast(Mapping[str, object], item) for item in value if isinstance(item, Mapping))


def _surface_family_ids(payload: Mapping[str, object]) -> frozenset[str]:
    return frozenset(
        _string(item.get('id')) for item in _mapping_list(payload.get('surface_families'))
    )


def _feedback_loop_ids(payload: Mapping[str, object]) -> frozenset[str]:
    return frozenset(
        _string(item.get('id')) for item in _mapping_list(payload.get('feedback_loops'))
    )


def _review_trigger_ids(payload: Mapping[str, object]) -> frozenset[str]:
    return frozenset(
        _string(item.get('id')) for item in _mapping_list(payload.get('review_triggers'))
    )


def _collect_feedback_loop_ref_issues(
    item: Mapping[str, object],
    issues: list[str],
    *,
    feedback_loop_ids: frozenset[str],
    prefix: str,
) -> None:
    feedback_loop_refs = _string_tuple(item.get('feedback_loop_refs'))
    if not feedback_loop_refs:
        issues.append(f'{prefix}.feedback_loop_refs must be a non-empty list')
        return
    for raw_ref in feedback_loop_refs:
        if raw_ref not in feedback_loop_ids:
            issues.append(
                f'{prefix}.feedback_loop_refs references unknown feedback loop: {raw_ref}'
            )


def _string(value: object) -> str:
    return str(value or '').strip() if isinstance(value, str) else ''


def _string_tuple(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(_string(item) for item in value if _string(item))


def _parse_iso_date(value: str) -> date | None:
    if not _ISO_DATE_RE.match(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None
