"""Agent harness external-reference validation.

Responsibility: validate non-authoritative external harness analogues in the surface map.
Usage: imported by the package-owned surface-map doctor and focused tests.
Boundary: pure local validation only; external URLs are evidence labels, not fetch targets.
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
_VALID_EXTERNAL_MECHANISM_FACETS = frozenset(
    {
        'adapter-membrane',
        'archive-closeout',
        'governing-principles',
        'implementation-execution',
        'isolated-worktrees',
        'quality-feedback-loop',
        'review-closeout',
        'skills-methods',
        'spec-change-lifecycle',
        'task-decomposition',
        'tool-resource-protocol',
    }
)

# ============================================================================
# Public API
# ============================================================================


def collect_external_reference_issues(
    root: Path,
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
        _collect_external_reference_row_issues(
            root,
            payload,
            item,
            issues,
            prefix=prefix,
            last_updated=last_updated,
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_external_reference_row_issues(
    root: Path,
    payload: Mapping[str, object],
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
    last_updated: date | None,
) -> None:
    _collect_required_text_field_issues(item, issues, prefix=prefix, fields=('name',))
    _collect_external_reference_url_issue(item, issues, prefix=prefix)
    _collect_external_reference_observed_date_issues(
        item,
        issues,
        prefix=prefix,
        last_updated=last_updated,
    )
    _collect_required_text_field_issues(
        item,
        issues,
        prefix=prefix,
        fields=('observed_pattern', 'repo_decision'),
    )
    _collect_external_reference_mechanism_issues(
        root,
        payload,
        item,
        issues,
        prefix=prefix,
    )
    _collect_external_reference_decision_issue(item, issues, prefix=prefix)


def _collect_external_reference_url_issue(
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
) -> None:
    url = _string(item.get('reference_url'))
    if not url.startswith(('https://', 'http://')):
        issues.append(f'{prefix}.reference_url must be absolute HTTP(S)')


def _collect_external_reference_observed_date_issues(
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
    last_updated: date | None,
) -> None:
    observed_date = _string(item.get('observed_date'))
    parsed_observed_date = _parse_iso_date(observed_date)
    if parsed_observed_date is None:
        issues.append(f'{prefix}.observed_date must use YYYY-MM-DD')
    elif last_updated is not None and parsed_observed_date > last_updated:
        issues.append(f'{prefix}.observed_date must not be later than last_updated')


def _collect_external_reference_mechanism_issues(
    root: Path,
    payload: Mapping[str, object],
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
) -> None:
    mechanism_facets = _string_tuple(item.get('mechanism_facets'))
    if not mechanism_facets:
        issues.append(f'{prefix}.mechanism_facets must be non-empty')
    elif any(facet not in _VALID_EXTERNAL_MECHANISM_FACETS for facet in mechanism_facets):
        issues.append(f'{prefix}.mechanism_facets must use bounded facet ids')

    repo_projection_refs = _string_tuple(item.get('repo_projection_refs'))
    if not repo_projection_refs:
        issues.append(f'{prefix}.repo_projection_refs must be non-empty')
    for raw_ref in repo_projection_refs:
        _collect_map_or_artifact_ref_issue(
            root,
            payload,
            raw_ref,
            prefix,
            'repo_projection_refs',
            issues,
        )


def _collect_external_reference_decision_issue(
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
) -> None:
    decision = _string(item.get('repo_decision'))
    if decision and not any(
        token in decision.lower() for token in ('reference', 'evidence', 'do not', 'not ')
    ):
        issues.append(
            f'{prefix}.repo_decision must keep the reference evidentiary or non-authoritative'
        )


def _collect_map_or_artifact_ref_issue(
    root: Path,
    payload: Mapping[str, object],
    raw_ref: str,
    prefix: str,
    field: str,
    issues: list[str],
) -> None:
    if not raw_ref:
        issues.append(f'{prefix}.{field} contains an empty ref')
        return
    if raw_ref.startswith(('http://', 'https://')):
        issues.append(
            f'{prefix}.{field} must reference map fields or repository artifacts: {raw_ref}'
        )
        return
    ref_path = raw_ref.split('#', maxsplit=1)[0]
    if '/' in ref_path:
        if not (root / ref_path).exists():
            issues.append(f'{prefix}.{field} missing repository artifact: {raw_ref}')
        return
    top_level_field = ref_path.split('.', maxsplit=1)[0]
    if top_level_field not in payload:
        issues.append(f'{prefix}.{field} references unknown map field: {raw_ref}')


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
