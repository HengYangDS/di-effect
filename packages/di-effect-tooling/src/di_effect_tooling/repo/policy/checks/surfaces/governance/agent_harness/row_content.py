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

# ============================================================================
# Types and Constants
# ============================================================================

_ISO_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_REQUIRED_EXTERNAL_REFERENCE_IDS = frozenset(
    {'openspec-upstream', 'github-spec-kit', 'superpowers', 'mcp'}
)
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


def collect_external_reference_issues(
    payload: Mapping[str, object],
    issues: list[str],
    *,
    map_rel_path: Path,
) -> None:
    """Append external reference row-content validation issues."""
    refs = _mapping_list(payload.get('external_reference_models'))
    if not refs:
        issues.append(
            f'{map_rel_path.as_posix()}: external_reference_models must be a non-empty list'
        )
        return
    ids = tuple(_string(item.get('id')) for item in refs)
    _collect_required_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='external_reference_models',
        actual_ids=ids,
        required_ids=_REQUIRED_EXTERNAL_REFERENCE_IDS,
    )
    _collect_duplicate_id_issues(
        issues,
        map_rel_path=map_rel_path,
        field='external_reference_models',
        actual_ids=ids,
    )
    last_updated = _parse_iso_date(_string(payload.get('last_updated')))
    for item in refs:
        ref_id = _string(item.get('id')) or '<missing-id>'
        prefix = f'{map_rel_path.as_posix()}: external_reference_models[{ref_id}]'
        _collect_required_text_field_issues(item, issues, prefix=prefix, fields=('name',))
        url = _string(item.get('reference_url'))
        if not url.startswith(('https://', 'http://')):
            issues.append(f'{prefix}.reference_url must be absolute HTTP(S)')
        observed_date = _string(item.get('observed_date'))
        parsed_observed_date = _parse_iso_date(observed_date)
        if parsed_observed_date is None:
            issues.append(f'{prefix}.observed_date must use YYYY-MM-DD')
        elif last_updated is not None and parsed_observed_date > last_updated:
            issues.append(f'{prefix}.observed_date must not be later than last_updated')
        _collect_required_text_field_issues(
            item,
            issues,
            prefix=prefix,
            fields=('observed_pattern', 'repo_decision'),
        )
        decision = _string(item.get('repo_decision'))
        if decision and not any(
            token in decision.lower() for token in ('reference', 'evidence', 'do not', 'not ')
        ):
            issues.append(
                f'{prefix}.repo_decision must keep the reference evidentiary or non-authoritative'
            )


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
        covered_by = _string_tuple(item.get('covered_by'))
        if not covered_by:
            issues.append(f'{prefix}.covered_by must be a non-empty list')
            continue
        for raw_ref in covered_by:
            _collect_covered_by_ref_issue(root, payload, raw_ref, prefix, issues)


def collect_completeness_test_issues(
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


def collect_coverage_finding_issues(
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
                item,
                issues,
                prefix=prefix,
                opened_date=parsed_opened_date,
                last_updated=last_updated,
            )
        if status == 'deferred':
            _collect_deferred_maintenance_question_issues(root, item, issues, prefix=prefix)


def collect_review_trigger_issues(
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
    for item in rows:
        trigger_id = _string(item.get('id')) or '<missing-id>'
        prefix = f'{map_rel_path.as_posix()}: review_triggers[{trigger_id}]'
        _collect_required_text_field_issues(
            item,
            issues,
            prefix=prefix,
            fields=('trigger', 'required_action'),
        )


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
            _collect_repo_artifact_ref_issue(root, raw_ref, prefix, 'proof_refs', issues)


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
    if not raw_ref:
        issues.append(f'{prefix}.covered_by contains an empty ref')
        return
    if raw_ref.startswith(('http://', 'https://')):
        issues.append(
            f'{prefix}.covered_by must reference map fields or repository artifacts: {raw_ref}'
        )
        return
    ref_path = raw_ref.split('#', maxsplit=1)[0]
    if '/' in ref_path:
        if not (root / ref_path).exists():
            issues.append(f'{prefix}.covered_by missing repository artifact: {raw_ref}')
        return
    top_level_field = ref_path.split('.', maxsplit=1)[0]
    if top_level_field not in payload:
        issues.append(f'{prefix}.covered_by references unknown map field: {raw_ref}')


def _collect_repo_artifact_ref_issue(
    root: Path,
    raw_ref: str,
    prefix: str,
    field: str,
    issues: list[str],
) -> None:
    if not raw_ref:
        issues.append(f'{prefix}.{field} contains an empty ref')
        return
    if raw_ref.startswith(('http://', 'https://')):
        issues.append(f'{prefix}.{field} must reference repository artifacts: {raw_ref}')
        return
    ref_path = raw_ref.split('#', maxsplit=1)[0]
    if not ref_path:
        issues.append(f'{prefix}.{field} contains an empty path')
        return
    if '*' in ref_path:
        if not tuple(root.glob(ref_path)):
            issues.append(f'{prefix}.{field} glob has no matches: {raw_ref}')
        return
    if not (root / ref_path).exists():
        issues.append(f'{prefix}.{field} missing repository artifact: {raw_ref}')


def _collect_decided_maintenance_question_issues(
    root: Path,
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
        _collect_repo_artifact_ref_issue(root, raw_ref, prefix, 'proof_refs', issues)


def _collect_deferred_maintenance_question_issues(
    root: Path,
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
) -> None:
    if not _string(item.get('revisit_trigger')):
        issues.append(
            f'{prefix}.revisit_trigger must be non-empty for deferred maintenance questions'
        )
    proof_refs = _string_tuple(item.get('proof_refs'))
    if not proof_refs:
        issues.append(f'{prefix}.proof_refs must be non-empty for deferred maintenance questions')
        return
    for raw_ref in proof_refs:
        _collect_repo_artifact_ref_issue(root, raw_ref, prefix, 'proof_refs', issues)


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
