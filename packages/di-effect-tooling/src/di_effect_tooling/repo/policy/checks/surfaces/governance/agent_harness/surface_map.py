"""Agent harness surface-map policy checks.

Responsibility: validate the machine-readable agent harness surface map against Tao-layer
boundaries and canonical repository paths.
Usage: import from the package-owned CLI surface and focused tests.
Boundary: read-only map inspection only; no repository mutation or runtime state generation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.dossier_consistency import (
    collect_dossier_residue_drift_issues,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Agent harness surface map'
CHECK_HINT = (
    'Update docs/_meta/agent_harness_surface_map.json or the canonical surface it references; '
    'runtime var/ paths may stay absent in a clean checkout.'
)
MAP_REL_PATH = Path('docs') / '_meta' / 'agent_harness_surface_map.json'
_ISO_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_EXPECTED_SCHEMA_VERSION = 2
_EXPECTED_TAO_CHAIN = (
    'tao',
    'subject',
    'contract',
    'ir',
    'transition',
    'inscription',
    'chronicle',
    'evolve',
)
_VALID_TAO_LAYERS = frozenset(_EXPECTED_TAO_CHAIN)
_VALID_AXES = frozenset({'normative', 'evidentiary', 'projection'})
_EXPECTED_SURFACE_IDS = (
    'tao',
    'agent-entrypoints',
    'active-directives',
    'openspec',
    'skills',
    'mcp',
    'control-plane',
    'task-worktrees',
    'proof-lanes',
    'chronicle',
    'machine-manifests',
    'completion-claims',
)
_REQUIRED_EXTERNAL_REFERENCE_IDS = frozenset(
    {'openspec-upstream', 'github-spec-kit', 'superpowers', 'mcp'}
)
_EXTERNAL_VOCABULARY_TARGET_SURFACE_IDS = frozenset({'agent-entrypoints', 'active-directives'})
_EXTERNAL_REFERENCE_TERM_ALIASES = {
    'github-spec-kit': ('Spec Kit', 'spec-kit'),
    'openspec-upstream': ('OpenSpec upstream',),
    'superpowers': ('Superpowers', 'obra/superpowers'),
}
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
    }
)
_REQUIRED_RESIDUE_STATUS_IDS = frozenset(
    {
        'wide-harness-coverage-principle',
        'agent-harness-surface-map',
        'chronicle-bound-completion-claims',
        'agent-harness-doctor',
        'agent-harness-residue-status',
        'generated-harness-status-report',
        'external-vocabulary-drift-guard',
    }
)
_VALID_RESIDUE_STATUSES = frozenset({'accepted', 'closed', 'open', 'rejected'})
_PROOF_REQUIRED_RESIDUE_STATUSES = frozenset({'accepted', 'closed'})
_AUTHORITY_TEXT_REQUIREMENTS = {
    'source_text': ('Tao is NOT:',),
    'normative_authority_ref': ('Agent Harness Surface Maps Stay Bounded To Tao Layers',),
    'analysis_dossier': (
        'Conversation Coverage Ledger',
        'First-Principles Completeness Tests',
        'Destructive Option Set',
    ),
}

# ============================================================================
# Public API
# ============================================================================


def collect_agent_harness_surface_map_issues(root: Path) -> Sequence[str]:
    """Return validation issues for the agent harness surface map."""
    map_path = root / MAP_REL_PATH
    if not map_path.is_file():
        return (f'{MAP_REL_PATH.as_posix()}: missing agent harness surface map',)
    try:
        payload = load_json_mapping(map_path, encoding='utf-8')
    except (OSError, ValueError) as exc:
        return (f'{MAP_REL_PATH.as_posix()}: invalid JSON map: {exc}',)

    issues: list[str] = []
    _collect_top_level_issues(payload, issues)
    _collect_authority_issues(root, payload, issues)
    _collect_surface_family_issues(root, payload, issues)
    _collect_external_reference_issues(payload, issues)
    _collect_external_vocabulary_drift_issues(root, payload, issues)
    _collect_id_list_issues(
        payload,
        issues,
        field='conversation_constraints',
        required_ids=_REQUIRED_CONSTRAINT_IDS,
    )
    _collect_completeness_test_issues(payload, issues)
    _collect_id_list_issues(
        payload,
        issues,
        field='coverage_findings',
        required_ids=_REQUIRED_COVERAGE_FINDING_IDS,
    )
    _collect_residue_status_issues(root, payload, issues)
    issues.extend(collect_dossier_residue_drift_issues(root, payload, map_rel_path=MAP_REL_PATH))
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_top_level_issues(payload: Mapping[str, object], issues: list[str]) -> None:
    if payload.get('schema_version') != _EXPECTED_SCHEMA_VERSION:
        issues.append(
            f'{MAP_REL_PATH.as_posix()}: schema_version must be {_EXPECTED_SCHEMA_VERSION}'
        )
    if _string_tuple(payload.get('tao_chain')) != _EXPECTED_TAO_CHAIN:
        issues.append(f'{MAP_REL_PATH.as_posix()}: tao_chain must be {list(_EXPECTED_TAO_CHAIN)!r}')
    thesis = _string(payload.get('thesis'))
    if 'not a new lifecycle authority' not in thesis:
        issues.append(
            f'{MAP_REL_PATH.as_posix()}: thesis must state that the harness is not a new lifecycle authority'
        )


def _collect_authority_issues(
    root: Path,
    payload: Mapping[str, object],
    issues: list[str],
) -> None:
    authority = _mapping(payload.get('authority'))
    if not authority:
        issues.append(f'{MAP_REL_PATH.as_posix()}: authority must be a non-empty object')
        return
    for field, expected_fragments in _AUTHORITY_TEXT_REQUIREMENTS.items():
        raw_path = _string(authority.get(field))
        if not raw_path:
            issues.append(f'{MAP_REL_PATH.as_posix()}: authority.{field} must be set')
            continue
        path = root / raw_path
        if not path.is_file():
            issues.append(f'{MAP_REL_PATH.as_posix()}: authority.{field} missing path {raw_path}')
            continue
        try:
            source = read_text(path, encoding='utf-8')
        except OSError as exc:
            issues.append(
                f'{MAP_REL_PATH.as_posix()}: authority.{field} unreadable path {raw_path}: {exc}'
            )
            continue
        for fragment in expected_fragments:
            if fragment not in source:
                issues.append(
                    f'{MAP_REL_PATH.as_posix()}: authority.{field} path {raw_path} '
                    f'must contain {fragment!r}'
                )


def _collect_surface_family_issues(
    root: Path,
    payload: Mapping[str, object],
    issues: list[str],
) -> None:
    families = _mapping_list(payload.get('surface_families'))
    if not families:
        issues.append(f'{MAP_REL_PATH.as_posix()}: surface_families must be a non-empty list')
        return
    ids = tuple(_string(item.get('id')) for item in families)
    _collect_exact_id_set_issues(
        issues,
        field='surface_families',
        actual_ids=ids,
        expected_ids=_EXPECTED_SURFACE_IDS,
    )
    for item in families:
        _collect_one_surface_family_issues(root, item, issues)


def _collect_one_surface_family_issues(
    root: Path,
    item: Mapping[str, object],
    issues: list[str],
) -> None:
    surface_id = _string(item.get('id')) or '<missing-id>'
    prefix = f'{MAP_REL_PATH.as_posix()}: surface_families[{surface_id}]'
    for field in ('name', 'role', 'gap'):
        if not _string(item.get(field)):
            issues.append(f'{prefix}.{field} must be non-empty')
    tao_layer = _string(item.get('tao_layer'))
    if tao_layer not in _VALID_TAO_LAYERS:
        issues.append(f'{prefix}.tao_layer invalid: {tao_layer!r}')
    axis = _string(item.get('axis'))
    if axis not in _VALID_AXES:
        issues.append(f'{prefix}.axis invalid: {axis!r}')
    canonical_paths = _string_tuple(item.get('canonical_paths'))
    if not canonical_paths:
        issues.append(f'{prefix}.canonical_paths must be non-empty')
    for raw_path in canonical_paths:
        _collect_canonical_path_issue(root, raw_path, prefix, issues)
    if not _string_tuple(item.get('must_not_own')):
        issues.append(f'{prefix}.must_not_own must be non-empty')


def _collect_canonical_path_issue(
    root: Path,
    raw_path: str,
    prefix: str,
    issues: list[str],
) -> None:
    if not raw_path:
        issues.append(f'{prefix}.canonical_paths contains an empty path')
        return
    if raw_path.startswith('var/'):
        return
    if '*' in raw_path:
        matches = tuple(root.glob(raw_path))
        if not matches:
            issues.append(f'{prefix}.canonical_paths glob has no matches: {raw_path}')
        return
    if not (root / raw_path).exists():
        issues.append(f'{prefix}.canonical_paths missing path: {raw_path}')


def _collect_external_reference_issues(
    payload: Mapping[str, object],
    issues: list[str],
) -> None:
    refs = _mapping_list(payload.get('external_reference_models'))
    if not refs:
        issues.append(
            f'{MAP_REL_PATH.as_posix()}: external_reference_models must be a non-empty list'
        )
        return
    ids = tuple(_string(item.get('id')) for item in refs)
    _collect_required_id_issues(
        issues,
        field='external_reference_models',
        actual_ids=ids,
        required_ids=_REQUIRED_EXTERNAL_REFERENCE_IDS,
    )
    for item in refs:
        ref_id = _string(item.get('id')) or '<missing-id>'
        url = _string(item.get('reference_url'))
        if not url.startswith(('https://', 'http://')):
            issues.append(
                f'{MAP_REL_PATH.as_posix()}: external_reference_models[{ref_id}].reference_url must be absolute HTTP(S)'
            )
        observed_date = _string(item.get('observed_date'))
        if not _ISO_DATE_RE.match(observed_date):
            issues.append(
                f'{MAP_REL_PATH.as_posix()}: '
                f'external_reference_models[{ref_id}].observed_date must use YYYY-MM-DD'
            )
        decision = _string(item.get('repo_decision')).lower()
        if not any(token in decision for token in ('reference', 'evidence', 'do not', 'not ')):
            issues.append(
                f'{MAP_REL_PATH.as_posix()}: external_reference_models[{ref_id}].repo_decision must keep the reference evidentiary or non-authoritative'
            )


def _collect_external_vocabulary_drift_issues(
    root: Path,
    payload: Mapping[str, object],
    issues: list[str],
) -> None:
    surface_ids = frozenset(
        _string(item.get('id')) for item in _mapping_list(payload.get('surface_families'))
    )
    terms = _external_reference_terms(payload, local_surface_ids=surface_ids)
    if not terms:
        return
    for rel_path in _external_vocabulary_target_paths(root, payload):
        source_path = root / rel_path
        try:
            lines = read_lines(source_path, encoding='utf-8')
        except OSError as exc:
            issues.append(
                f'{MAP_REL_PATH.as_posix()}: external vocabulary target unreadable '
                f'{rel_path}: {exc}'
            )
            continue
        for line_no, line in enumerate(lines, 1):
            for term in terms:
                if term.lower() not in line.lower():
                    continue
                issues.append(
                    f'{MAP_REL_PATH.as_posix()}: external vocabulary drift in '
                    f'{rel_path}:{line_no}: external harness analogue {term!r} must stay '
                    'in research evidence or OpenSpec rationale, not agent authority'
                )
                break


def _external_reference_terms(
    payload: Mapping[str, object],
    *,
    local_surface_ids: frozenset[str],
) -> tuple[str, ...]:
    terms: set[str] = set()
    for item in _mapping_list(payload.get('external_reference_models')):
        ref_id = _string(item.get('id'))
        if not ref_id or ref_id in local_surface_ids:
            continue
        terms.update(
            term.strip()
            for term in _EXTERNAL_REFERENCE_TERM_ALIASES.get(ref_id, ())
            if term.strip()
        )
        name = _string(item.get('name'))
        if name:
            terms.add(name)
    return tuple(sorted(terms, key=lambda value: (-len(value), value.lower())))


def _external_vocabulary_target_paths(
    root: Path,
    payload: Mapping[str, object],
) -> tuple[str, ...]:
    targets: set[str] = set()
    for family in _mapping_list(payload.get('surface_families')):
        if _string(family.get('id')) not in _EXTERNAL_VOCABULARY_TARGET_SURFACE_IDS:
            continue
        for raw_path in _string_tuple(family.get('canonical_paths')):
            targets.update(_resolved_text_target_paths(root, raw_path))
    return tuple(sorted(targets))


def _resolved_text_target_paths(root: Path, raw_path: str) -> tuple[str, ...]:
    if not raw_path or raw_path.startswith('var/'):
        return ()
    if '*' in raw_path:
        return tuple(
            sorted(
                path.relative_to(root).as_posix() for path in root.glob(raw_path) if path.is_file()
            )
        )
    path = root / raw_path
    if path.is_file():
        return (path.relative_to(root).as_posix(),)
    return ()


def _collect_id_list_issues(
    payload: Mapping[str, object],
    issues: list[str],
    *,
    field: str,
    required_ids: frozenset[str],
) -> None:
    rows = _mapping_list(payload.get(field))
    if not rows:
        issues.append(f'{MAP_REL_PATH.as_posix()}: {field} must be a non-empty list')
        return
    _collect_required_id_issues(
        issues,
        field=field,
        actual_ids=tuple(_string(item.get('id')) for item in rows),
        required_ids=required_ids,
    )


def _collect_completeness_test_issues(
    payload: Mapping[str, object],
    issues: list[str],
) -> None:
    tests = _mapping_list(payload.get('completeness_tests'))
    if not tests:
        issues.append(f'{MAP_REL_PATH.as_posix()}: completeness_tests must be a non-empty list')
        return
    _collect_required_id_issues(
        issues,
        field='completeness_tests',
        actual_ids=tuple(_string(item.get('id')) for item in tests),
        required_ids=_REQUIRED_COMPLETENESS_TEST_IDS,
    )
    for item in tests:
        test_id = _string(item.get('id')) or '<missing-id>'
        answer = _string(item.get('expected_answer'))
        if not answer.startswith('No.'):
            issues.append(
                f'{MAP_REL_PATH.as_posix()}: completeness_tests[{test_id}].expected_answer must start with "No."'
            )


def _collect_residue_status_issues(
    root: Path,
    payload: Mapping[str, object],
    issues: list[str],
) -> None:
    residues = _mapping_list(payload.get('residue_status'))
    if not residues:
        issues.append(f'{MAP_REL_PATH.as_posix()}: residue_status must be a non-empty list')
        return
    residue_ids = tuple(_string(item.get('id')) for item in residues)
    _collect_required_id_issues(
        issues,
        field='residue_status',
        actual_ids=residue_ids,
        required_ids=_REQUIRED_RESIDUE_STATUS_IDS,
    )
    _collect_duplicate_id_issues(issues, field='residue_status', actual_ids=residue_ids)
    surface_ids = frozenset(
        _string(item.get('id')) for item in _mapping_list(payload.get('surface_families'))
    )
    finding_ids = frozenset(
        _string(item.get('id')) for item in _mapping_list(payload.get('coverage_findings'))
    )
    represented_finding_ids: set[str] = set()
    for item in residues:
        _collect_one_residue_status_issue(
            root,
            item,
            issues,
            surface_ids=surface_ids,
            finding_ids=finding_ids,
            represented_finding_ids=represented_finding_ids,
        )
    missing_finding_ids = sorted(finding_ids - represented_finding_ids)
    if missing_finding_ids:
        issues.append(
            f'{MAP_REL_PATH.as_posix()}: residue_status does not represent coverage_findings ids: '
            f'{missing_finding_ids!r}'
        )


def _collect_one_residue_status_issue(
    root: Path,
    item: Mapping[str, object],
    issues: list[str],
    *,
    surface_ids: frozenset[str],
    finding_ids: frozenset[str],
    represented_finding_ids: set[str],
) -> None:
    residue_id = _string(item.get('id')) or '<missing-id>'
    prefix = f'{MAP_REL_PATH.as_posix()}: residue_status[{residue_id}]'
    status = _string(item.get('status'))
    if status not in _VALID_RESIDUE_STATUSES:
        issues.append(f'{prefix}.status invalid: {status!r}')
    owner_surface = _string(item.get('owner_surface'))
    if owner_surface not in surface_ids:
        issues.append(f'{prefix}.owner_surface must reference a declared surface family')
    if not _string(item.get('summary')):
        issues.append(f'{prefix}.summary must be non-empty')
    _collect_residue_source_finding_issues(
        item,
        issues,
        prefix=prefix,
        finding_ids=finding_ids,
        represented_finding_ids=represented_finding_ids,
    )
    _collect_residue_state_issues(root, item, status, prefix, issues)


def _collect_residue_source_finding_issues(
    item: Mapping[str, object],
    issues: list[str],
    *,
    prefix: str,
    finding_ids: frozenset[str],
    represented_finding_ids: set[str],
) -> None:
    source_finding_ids = _string_tuple(item.get('source_finding_ids'))
    for finding_id in source_finding_ids:
        if finding_id not in finding_ids:
            issues.append(f'{prefix}.source_finding_ids references unknown id: {finding_id!r}')
        else:
            represented_finding_ids.add(finding_id)


def _collect_residue_state_issues(
    root: Path,
    item: Mapping[str, object],
    status: str,
    prefix: str,
    issues: list[str],
) -> None:
    if status in _PROOF_REQUIRED_RESIDUE_STATUSES:
        proof_refs = _string_tuple(item.get('proof_refs'))
        if not proof_refs:
            issues.append(f'{prefix}.proof_refs must be non-empty for {status} residue')
        for raw_ref in proof_refs:
            _collect_residue_proof_ref_issue(root, raw_ref, prefix, issues)
    if status == 'open' and not _string(item.get('next_action')):
        issues.append(f'{prefix}.next_action must be non-empty for open residue')
    if status == 'rejected' and not _string(item.get('rationale')):
        issues.append(f'{prefix}.rationale must be non-empty for rejected residue')


def _collect_residue_proof_ref_issue(
    root: Path,
    raw_ref: str,
    prefix: str,
    issues: list[str],
) -> None:
    ref_path = raw_ref.split('#', maxsplit=1)[0]
    if not ref_path:
        issues.append(f'{prefix}.proof_refs contains an empty path')
        return
    if ref_path.startswith(('http://', 'https://')):
        issues.append(f'{prefix}.proof_refs must be repository refs, not external URLs: {raw_ref}')
        return
    if ref_path.startswith('var/'):
        issues.append(f'{prefix}.proof_refs must not use runtime var paths for closed residue')
        return
    if '*' in ref_path:
        if not tuple(root.glob(ref_path)):
            issues.append(f'{prefix}.proof_refs glob has no matches: {raw_ref}')
        return
    if not (root / ref_path).exists():
        issues.append(f'{prefix}.proof_refs missing path: {raw_ref}')


def _collect_exact_id_set_issues(
    issues: list[str],
    *,
    field: str,
    actual_ids: Sequence[str],
    expected_ids: Sequence[str],
) -> None:
    _collect_required_id_issues(
        issues,
        field=field,
        actual_ids=actual_ids,
        required_ids=frozenset(expected_ids),
    )
    extras = sorted(set(actual_ids) - set(expected_ids))
    if extras:
        issues.append(f'{MAP_REL_PATH.as_posix()}: {field} has unexpected ids: {extras!r}')
    duplicates = sorted({item for item in actual_ids if actual_ids.count(item) > 1})
    if duplicates:
        issues.append(f'{MAP_REL_PATH.as_posix()}: {field} has duplicate ids: {duplicates!r}')


def _collect_duplicate_id_issues(
    issues: list[str],
    *,
    field: str,
    actual_ids: Sequence[str],
) -> None:
    duplicates = sorted({item for item in actual_ids if actual_ids.count(item) > 1})
    if duplicates:
        issues.append(f'{MAP_REL_PATH.as_posix()}: {field} has duplicate ids: {duplicates!r}')


def _collect_required_id_issues(
    issues: list[str],
    *,
    field: str,
    actual_ids: Sequence[str],
    required_ids: frozenset[str],
) -> None:
    missing = sorted(required_ids - set(actual_ids))
    if missing:
        issues.append(f'{MAP_REL_PATH.as_posix()}: {field} missing ids: {missing!r}')


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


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
