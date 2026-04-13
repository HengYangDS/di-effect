"""Shared support helpers for governance-kernel planning and validation.

Responsibility: Provide shared loaders, payload coercion, and stage/scope helpers.
Usage: Import from governance-kernel support modules and wrappers.
Boundary: Reads tracked kernel files and returns normalized in-memory payloads only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import load_toml_mapping
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_STAGE_ORDER',
    'GOVERNANCE_KERNEL_EXCEPTIONS_PATH',
    'GOVERNANCE_KERNEL_PIVOTS_PATH',
    'GOVERNANCE_KERNEL_SCHEMA_PATH',
    'load_governance_kernel_exceptions',
    'load_governance_kernel_pivots',
    'load_governance_kernel_schema',
]

# ============================================================================
# Types and Constants
# ============================================================================

GOVERNANCE_KERNEL_SCHEMA_PATH = Path('system/kernel.schema.json')
GOVERNANCE_KERNEL_PIVOTS_PATH = Path('system/pivots.toml')
GOVERNANCE_KERNEL_EXCEPTIONS_PATH = GOVERNANCE_KERNEL_PIVOTS_PATH

_PIVOT_TO_CLAIM_ID = {
    'repo.kernel': 'kernel-governance',
    'repo.openspec': 'openspec-truth',
    'repo.mcp': 'mcp-assembly',
    'repo.work': 'work-control',
    'repo.runtime': 'runtime-shells',
    'repo.collaboration': 'collaboration-runtime',
    'repo.docs': 'docos-governance',
    'repo.policy': 'repoos-governance',
    'repo.proof': 'proof-fabric',
    'repo.reflection': 'governance-reflection',
    'repo.capability': 'capability-landscape',
}
_CLAIM_TO_PIVOT_ID = {claim_id: pivot_id for pivot_id, claim_id in _PIVOT_TO_CLAIM_ID.items()}

DEFAULT_STAGE_ORDER = (
    'scaffold',
    'edit',
    'commit',
    'push',
    'ci_fast',
    'ci_full',
    'scheduled',
)

# ============================================================================
# Public API
# ============================================================================


def load_governance_kernel_schema(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the governance kernel JSON schema.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, object]: The JSON schema payload.
    """
    path = _resolve_kernel_path(root, GOVERNANCE_KERNEL_SCHEMA_PATH)
    raw_payload = load_json_mapping(path, encoding='utf-8')
    return {str(key): value for key, value in raw_payload.items()}


def load_governance_kernel_pivots(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the canonical pivot registry.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, object]: The pivot registry payload.
    """
    path = _resolve_kernel_path(root, GOVERNANCE_KERNEL_PIVOTS_PATH)
    return _load_toml_dict(path, label='Governance kernel pivots')


def load_governance_kernel_exceptions(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the governance kernel exception registry from the canonical pivot registry.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, object]: The projected exception registry payload.
    """
    pivots_payload = load_governance_kernel_pivots(root)
    waivers = _mapping(pivots_payload.get('waivers'), label='pivots.waivers')
    entries = []
    pivots_root = _mapping(pivots_payload.get('pivots'), label='pivots')
    repo_pivots = _mapping(pivots_root.get('repo'), label='pivots.repo')
    for pivot_name, pivot_payload in repo_pivots.items():
        pivot_id = f'repo.{pivot_name}'
        payload = _mapping(pivot_payload, label=f'pivot {pivot_id}')
        raw_waivers = payload.get('waiver')
        if not raw_waivers:
            continue
        items = (
            [raw_waivers]
            if isinstance(raw_waivers, dict)
            else (raw_waivers if isinstance(raw_waivers, list) else [])
        )
        for item in items:
            entry = _mapping(item, label=f'waiver in {pivot_id}')
            entry['subject_id'] = pivot_id
            entry['claim_id'] = _PIVOT_TO_CLAIM_ID.get(pivot_id) or pivot_id
            entries.append(entry)
    policy = _mapping(waivers.get('policy'), label='waivers.policy')
    if 'require_pivot_id' in policy:
        policy['require_subject_id'] = policy['require_claim_id'] = policy['require_pivot_id']
    example_entry = _mapping(waivers.get('example_entry'), label='waivers.example_entry')
    ex_id = str(example_entry.get('pivot_id') or 'repo.docs')
    example_entry['subject_id'], example_entry['claim_id'] = (
        ex_id,
        _PIVOT_TO_CLAIM_ID.get(ex_id) or ex_id,
    )
    return {
        'meta': _mapping(pivots_payload.get('meta'), label='meta'),
        'policy': policy,
        'review': _mapping(waivers.get('review'), label='waivers.review'),
        'empty_state': _mapping(waivers.get('empty_state'), label='waivers.empty_state'),
        'example_entry': example_entry,
        'entries': entries,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_kernel_path(root: Optional[Path], rel_path: Path) -> Path:
    base = root or repo_root()
    return (base / rel_path).resolve()


def _load_bootstrap_payload(
    issues: List[str],
    label: str,
    loader: Callable[[Optional[Path]], Dict[str, object]],
    root: Optional[Path],
) -> Optional[Dict[str, object]]:
    try:
        return loader(root)
    except Exception as exc:  # noqa: BLE001 - bootstrap validation should aggregate issues
        issues.append(f'{label} failed: {exc}')
        return None


def _run_bootstrap_validation(
    label: str,
    validator: Callable[..., List[str]],
    *args,
) -> List[str]:
    try:
        return validator(*args)
    except Exception as exc:  # noqa: BLE001 - validation should aggregate issues
        return [f'{label} failed: {exc}']


def _load_toml_dict(path: Path, *, label: str) -> Dict[str, object]:
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except TypeError as exc:
        raise TypeError(f'{label} must be a TOML table root.') from exc


def _mapping(value: object, *, label: str) -> Dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError(f'{label} must be a mapping.')
    return {str(key): item for key, item in value.items()}


def _table_sequence(value: object, *, label: str) -> Tuple[Dict[str, object], ...]:
    if not isinstance(value, list):
        raise TypeError(f'{label} must be a table-array list.')
    return tuple(_mapping(item, label=label) for item in value)


def _string_list(value: object) -> Tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    items = []
    for item in value:
        token = str(item or '').strip()
        if token:
            items.append(token)
    return tuple(items)


def _ordered_unique_tokens(values: Sequence[object]) -> List[str]:
    ordered: List[str] = []
    seen = set()
    for raw in values:
        token = str(raw or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        ordered.append(token)
    return ordered


def _normalize_governance_path(value: object) -> str:
    return normalize_repo_path(value)


def _normalize_paths(paths: Sequence[object]) -> Tuple[str, ...]:
    ordered: List[str] = []
    seen = set()
    for raw in paths:
        token = _normalize_governance_path(raw)
        if not token or token in seen:
            continue
        seen.add(token)
        ordered.append(token)
    return tuple(ordered)


def _subject_id_for_claim_id(claim_id: object) -> str:
    token = str(claim_id or '').strip()
    if not token:
        return ''
    return str(_CLAIM_TO_PIVOT_ID.get(token) or token)


def _subject_ids_for_claim_ids(claim_ids: Sequence[object]) -> List[str]:
    subject_ids: List[str] = []
    seen = set()
    for claim_id in claim_ids:
        subject_id = _subject_id_for_claim_id(claim_id)
        if not subject_id or subject_id in seen:
            continue
        seen.add(subject_id)
        subject_ids.append(subject_id)
    return subject_ids


def _pivot_id_for_claim_id(claim_id: object) -> str:
    return _subject_id_for_claim_id(claim_id)


def _claims_payload(profile: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    raw_claims = profile.get('claims')
    if isinstance(raw_claims, dict):
        return {
            str(key): _mapping(value, label='claim {0}'.format(key))
            for key, value in raw_claims.items()
        }
    raw_subjects = profile.get('subjects')
    if isinstance(raw_subjects, dict):
        subjects = {
            str(key): _mapping(value, label='subject {0}'.format(key))
            for key, value in raw_subjects.items()
        }
        return _project_claims_from_subjects(subjects)
    claims = _mapping(profile.get('claims'), label='claims')
    return {
        str(key): _mapping(value, label='claim {0}'.format(key)) for key, value in claims.items()
    }


def _subjects_payload(profile: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    raw_subjects = profile.get('subjects')
    if isinstance(raw_subjects, dict):
        return {
            str(key): _mapping(value, label='subject {0}'.format(key))
            for key, value in raw_subjects.items()
        }
    claims = _claims_payload(profile)
    return _project_subjects_from_claims(claims)


def _project_claims_from_subjects(
    subjects: Dict[str, Dict[str, object]],
) -> Dict[str, Dict[str, object]]:
    claims: Dict[str, Dict[str, object]] = {}
    for subject_id, subject_payload in subjects.items():
        claim_id = str(subject_payload.get('claim_id') or '').strip() or _claim_id_for_subject_id(
            subject_id
        )
        if not claim_id:
            continue
        claims[claim_id] = {
            'description': str(subject_payload.get('description') or ''),
            'owner_globs': list(_string_list(subject_payload.get('owner_globs'))),
            'proof_sets': list(_string_list(subject_payload.get('proof_sets'))),
            'projection_sets': list(_string_list(subject_payload.get('projection_sets'))),
            'construction_sets': list(_string_list(subject_payload.get('construction_sets'))),
            'earliest_stage': str(subject_payload.get('earliest_stage') or ''),
            'supports_changed_only': bool(subject_payload.get('supports_changed_only')),
            'exception_policy': str(subject_payload.get('exception_policy') or ''),
        }
    return claims


def _project_subjects_from_claims(
    claims: Dict[str, Dict[str, object]],
) -> Dict[str, Dict[str, object]]:
    subjects: Dict[str, Dict[str, object]] = {}
    for claim_id, claim_payload in claims.items():
        subject_id = _subject_id_for_claim_id(claim_id)
        if not subject_id:
            continue
        subjects[subject_id] = {
            'claim_id': claim_id,
            'description': str(claim_payload.get('description') or ''),
            'owner_globs': list(_string_list(claim_payload.get('owner_globs'))),
            'proof_sets': list(_string_list(claim_payload.get('proof_sets'))),
            'projection_sets': list(_string_list(claim_payload.get('projection_sets'))),
            'construction_sets': list(_string_list(claim_payload.get('construction_sets'))),
            'earliest_stage': str(claim_payload.get('earliest_stage') or ''),
            'supports_changed_only': bool(claim_payload.get('supports_changed_only')),
            'exception_policy': str(claim_payload.get('exception_policy') or ''),
        }
    return subjects


def _subject_ids_by_claim_id(profile: Dict[str, object]) -> Dict[str, str]:
    subject_ids: Dict[str, str] = {}
    for subject_id, subject_payload in _subjects_payload(profile).items():
        claim_id = str(subject_payload.get('claim_id') or '').strip()
        if claim_id and claim_id not in subject_ids:
            subject_ids[claim_id] = subject_id
    return subject_ids


def _subject_id_for_profile_claim_id(profile: Dict[str, object], claim_id: object) -> str:
    token = str(claim_id or '').strip()
    if not token:
        return ''
    subject_id = _subject_ids_by_claim_id(profile).get(token)
    if subject_id:
        return subject_id
    return _subject_id_for_claim_id(token)


def _subject_ids_for_profile_claim_ids(
    profile: Dict[str, object],
    claim_ids: Sequence[object],
) -> List[str]:
    subject_ids: List[str] = []
    seen = set()
    for claim_id in claim_ids:
        subject_id = _subject_id_for_profile_claim_id(profile, claim_id)
        if not subject_id or subject_id in seen:
            continue
        seen.add(subject_id)
        subject_ids.append(subject_id)
    return subject_ids


def _proof_sets_payload(profile: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    proof_sets = _mapping(profile.get('proof_sets'), label='proof_sets')
    return {
        str(key): _mapping(value, label='proof set {0}'.format(key))
        for key, value in proof_sets.items()
    }


def _projection_sets_payload(profile: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    projection_sets = _mapping(profile.get('projection_sets'), label='projection_sets')
    return {
        str(key): _mapping(value, label='projection set {0}'.format(key))
        for key, value in projection_sets.items()
    }


def _construction_sets_payload(profile: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    construction_sets = _mapping(profile.get('construction_sets', {}), label='construction_sets')
    return {
        str(key): _mapping(value, label='construction set {0}'.format(key))
        for key, value in construction_sets.items()
    }


def _meta_version(profile: Dict[str, object]) -> int:
    meta = _mapping(profile.get('meta'), label='meta')
    value = meta.get('version')
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError('meta.version must be an integer.')
    return value


def _stage_order(profile: Dict[str, object]) -> Tuple[str, ...]:
    stages = _mapping(profile.get('stages'), label='stages')
    ordered = _string_list(stages.get('ordered'))
    return ordered or DEFAULT_STAGE_ORDER


def _require_stage(stage_order: Sequence[str], stage: str) -> str:
    token = str(stage or '').strip()
    if token not in stage_order:
        message = 'Unknown governance stage: {0}'.format(token or '<empty>')
        raise ValueError(message)
    return token


def _stage_leq(stage_order: Sequence[str], earliest: str, current: str) -> bool:
    return stage_order.index(str(earliest)) <= stage_order.index(str(current))


def _claim_order(profile: Dict[str, object]) -> Tuple[str, ...]:
    claims = set(_claims_payload(profile))
    subjects = _subjects_payload(profile)
    ordered = []
    for subject_id in _subject_order(profile):
        claim_id = str(subjects.get(subject_id, {}).get('claim_id') or '').strip()
        if claim_id in claims and claim_id not in ordered:
            ordered.append(claim_id)
    for claim_id in sorted(claims):
        if claim_id not in ordered:
            ordered.append(claim_id)
    return tuple(ordered)


def _subject_order(profile: Dict[str, object]) -> Tuple[str, ...]:
    subjects = set(_subjects_payload(profile))
    resolver = _mapping(profile.get('resolver'), label='resolver')
    ordered = [
        subject_id
        for subject_id in _string_list(resolver.get('subject_path_order'))
        if subject_id in subjects
    ]
    for subject_id in sorted(subjects):
        if subject_id not in ordered:
            ordered.append(subject_id)
    return tuple(ordered)


def _ordered_unique_claim_ids(
    profile: Dict[str, object],
    resolutions: Sequence[Dict[str, object]],
) -> List[str]:
    touched = {
        str(item.get('claim_id') or '').strip() for item in resolutions if item.get('claim_id')
    }
    return [claim_id for claim_id in _claim_order(profile) if claim_id in touched]


def _ordered_unique_subject_ids(
    profile: Dict[str, object],
    resolutions: Sequence[Dict[str, object]],
) -> List[str]:
    touched = {
        str(item.get('subject_id') or '').strip() for item in resolutions if item.get('subject_id')
    }
    return [subject_id for subject_id in _subject_order(profile) if subject_id in touched]


def _ordered_selected_subject_ids(
    profile: Dict[str, object],
    subject_ids: Sequence[object],
) -> List[str]:
    touched = set(_ordered_unique_tokens(subject_ids))
    return [subject_id for subject_id in _subject_order(profile) if subject_id in touched]


def _claim_id_for_subject_id(subject_id: object) -> str:
    token = str(subject_id or '').strip()
    if not token:
        return ''
    return _PIVOT_TO_CLAIM_ID.get(token) or token


def _exception_subject_id(profile: Dict[str, object], item_payload: Dict[str, object]) -> str:
    authored_subject_id = str(item_payload.get('subject_id') or '').strip()
    if authored_subject_id:
        return authored_subject_id
    return _subject_id_for_profile_claim_id(profile, item_payload.get('claim_id'))


def _exception_claim_id(profile: Dict[str, object], item_payload: Dict[str, object]) -> str:
    subject_id = _exception_subject_id(profile, item_payload)
    if subject_id:
        subject_payload = _subjects_payload(profile).get(subject_id, {})
        projected_claim_id = str(subject_payload.get('claim_id') or '').strip()
        if projected_claim_id:
            return projected_claim_id
        return _claim_id_for_subject_id(subject_id)
    return str(item_payload.get('claim_id') or '').strip()


def _claim_ids_for_subject_ids(
    profile: Dict[str, object],
    subject_ids: Sequence[object],
) -> List[str]:
    subjects = _subjects_payload(profile)
    touched = set()
    for subject_id in subject_ids:
        subject_token = str(subject_id or '').strip()
        claim_id = str(subjects.get(subject_token, {}).get('claim_id') or '').strip()
        if not claim_id:
            claim_id = _claim_id_for_subject_id(subject_id)
        if claim_id:
            touched.add(claim_id)
    return [claim_id for claim_id in _claim_order(profile) if claim_id in touched]


def _transition_id(stage: object, subject_ids: Sequence[object]) -> str:
    stage_token = str(stage or '').strip() or 'unknown'
    ordered_subject_ids = _ordered_unique_tokens(subject_ids)
    if not ordered_subject_ids:
        return 'transition.{0}.unresolved'.format(stage_token)
    return 'transition.{0}.{1}'.format(stage_token, '__'.join(ordered_subject_ids))


def _planned_transition_rows(
    *,
    stage: str,
    paths: Sequence[object],
    resolutions: Sequence[Dict[str, object]],
    subject_ids: Sequence[object],
    claim_ids: Sequence[object],
    principle_ids: Sequence[object],
    proof_ids: Sequence[object],
    projection_ids: Sequence[object],
    construction_ids: Sequence[object],
) -> List[Dict[str, object]]:
    ordered_subject_ids = _ordered_unique_tokens(subject_ids)
    ordered_claim_ids = _ordered_unique_tokens(claim_ids)
    if not ordered_subject_ids and not ordered_claim_ids:
        return []
    ordered_principle_ids = _ordered_unique_tokens(principle_ids)
    ordered_proof_ids = _ordered_unique_tokens(proof_ids)
    ordered_projection_ids = _ordered_unique_tokens(projection_ids)
    ordered_construction_ids = _ordered_unique_tokens(construction_ids)
    ordered_paths = _ordered_unique_tokens(paths)
    resolution_tokens = {
        str(item.get('resolution') or '').strip()
        for item in resolutions
        if isinstance(item, dict) and str(item.get('resolution') or '').strip()
    }
    reuse_decision = 'reuse'
    if (
        len(ordered_subject_ids) > 1
        or len(ordered_claim_ids) > 1
        or 'ordered' in resolution_tokens
        or 'fallback' in resolution_tokens
    ):
        reuse_decision = 'extract'
    elif 'default' in resolution_tokens:
        reuse_decision = 'extend'
    compaction_required = reuse_decision == 'extract'
    return [
        {
            'id': _transition_id(stage, ordered_subject_ids),
            'stage': str(stage or '').strip(),
            'subject_ids': ordered_subject_ids,
            'claim_ids': ordered_claim_ids,
            'principle_ids': ordered_principle_ids,
            'proof_set_ids': ordered_proof_ids,
            'projection_ids': ordered_projection_ids,
            'construction_set_ids': ordered_construction_ids,
            'reuse_decision': reuse_decision,
            'reuse_decision_source': 'inferred',
            'compaction_required': compaction_required,
            'verbs': _transition_verbs(
                paths=ordered_paths,
                principle_ids=ordered_principle_ids,
                proof_ids=ordered_proof_ids,
                projection_ids=ordered_projection_ids,
                construction_ids=ordered_construction_ids,
                compaction_required=compaction_required,
            ),
            'inscription_refs': ordered_paths,
        }
    ]


def _transition_verbs(
    *,
    paths: Sequence[object],
    principle_ids: Sequence[object],
    proof_ids: Sequence[object],
    projection_ids: Sequence[object],
    construction_ids: Sequence[object],
    compaction_required: bool,
) -> List[str]:
    verbs = ['resolve']
    if _ordered_unique_tokens(construction_ids):
        verbs.append('construct')
    if _ordered_unique_tokens(paths):
        verbs.append('change')
    if _ordered_unique_tokens(proof_ids):
        verbs.append('prove')
    if _ordered_unique_tokens(projection_ids):
        verbs.append('derive')
    if _ordered_unique_tokens(principle_ids) or _ordered_unique_tokens(proof_ids):
        verbs.append('verify')
    if compaction_required:
        verbs.append('evolve')
    return verbs


def _proof_ids_in_order(profile: Dict[str, object]) -> Tuple[str, ...]:
    stage_order = _stage_order(profile)
    proof_sets = _proof_sets_payload(profile)
    return tuple(
        proof_id
        for proof_id, _payload in sorted(
            proof_sets.items(),
            key=lambda item: (stage_order.index(str(item[1].get('earliest_stage'))), item[0]),
        )
    )


def _projection_ids_in_order(profile: Dict[str, object]) -> Tuple[str, ...]:
    return tuple(sorted(_projection_sets_payload(profile)))


def _selected_proof_ids(
    profile: Dict[str, object],
    paths: Sequence[str],
    subject_ids: Sequence[str],
    stage: str,
) -> List[str]:
    stage_order = _stage_order(profile)
    subjects = _subjects_payload(profile)
    proof_sets = _proof_sets_payload(profile)
    attached = set()
    for subject_id in _ordered_selected_subject_ids(profile, subject_ids):
        subject_payload = subjects.get(subject_id, {})
        attached.update(_string_list(subject_payload.get('proof_sets')))
    selected = []
    for proof_id in _proof_ids_in_order(profile):
        proof_payload = proof_sets[proof_id]
        earliest = str(proof_payload.get('earliest_stage') or '')
        if earliest not in stage_order or not _stage_leq(stage_order, earliest, stage):
            continue
        scopes = _string_list(proof_payload.get('path_scopes'))
        if _paths_match_any_scope(paths, scopes) or (not scopes and proof_id in attached):
            selected.append(proof_id)
    return selected


def _selected_projection_ids(profile: Dict[str, object], subject_ids: Sequence[str]) -> List[str]:
    subjects = _subjects_payload(profile)
    projection_order = _projection_ids_in_order(profile)
    selected: List[str] = []
    seen = set()
    for subject_id in _ordered_selected_subject_ids(profile, subject_ids):
        for projection_id in _string_list(subjects.get(subject_id, {}).get('projection_sets')):
            if projection_id not in projection_order or projection_id in seen:
                continue
            seen.add(projection_id)
            selected.append(projection_id)
    return selected


def _selected_construction_ids(
    profile: Dict[str, object],
    subject_ids: Sequence[str],
    stage: str,
) -> List[str]:
    if stage != 'scaffold':
        return []
    subjects = _subjects_payload(profile)
    construction_sets = _construction_sets_payload(profile)
    selected: List[str] = []
    seen = set()
    for subject_id in _ordered_selected_subject_ids(profile, subject_ids):
        for construction_id in _string_list(subjects.get(subject_id, {}).get('construction_sets')):
            if construction_id not in construction_sets or construction_id in seen:
                continue
            seen.add(construction_id)
            selected.append(construction_id)
    return selected


def _validate_exceptions_structure(
    profile: Dict[str, object],
    exceptions_payload: Dict[str, object],
    *,
    known_principle_ids: Sequence[str] = (),
) -> List[str]:
    issues: List[str] = []
    subjects = _subjects_payload(profile)
    claims = _claims_payload(profile)
    principle_id_set = set(known_principle_ids)
    policy = _mapping(exceptions_payload.get('policy'), label='exceptions.policy')
    review = _mapping(exceptions_payload.get('review'), label='exceptions.review')
    stage_order = _stage_order(profile)
    for stage_name in _string_list(review.get('required_stages')):
        if stage_name not in stage_order:
            issues.append(
                'exceptions.review.required_stages contains unknown stage: {0}'.format(stage_name)
            )
    example = exceptions_payload.get('example_entry')
    if isinstance(example, dict):
        issues.extend(
            _validate_exception_entry_structure(
                profile,
                subjects=subjects,
                claims=claims,
                item_payload=_mapping(example, label='exceptions.example_entry'),
                item_label='exceptions.example_entry',
                stage_order=stage_order,
                principle_id_set=principle_id_set,
                policy=policy,
            )
        )
    raw_entries = exceptions_payload.get('entries')
    if isinstance(raw_entries, list):
        for item in raw_entries:
            if not isinstance(item, dict):
                continue
            item_payload = _mapping(item, label='exceptions.entries')
            issues.extend(
                _validate_exception_entry_structure(
                    profile,
                    subjects=subjects,
                    claims=claims,
                    item_payload=item_payload,
                    item_label='exception entry {0}'.format(
                        str(item_payload.get('id') or '<missing>')
                    ),
                    stage_order=stage_order,
                    principle_id_set=principle_id_set,
                    policy=policy,
                )
            )
    if policy.get('single_registry') is not True:
        issues.append('exceptions.policy.single_registry must be true.')
    return issues


def _validate_exception_entry_structure(
    profile: Dict[str, object],
    *,
    subjects: Dict[str, Dict[str, object]],
    claims: Dict[str, Dict[str, object]],
    item_payload: Dict[str, object],
    item_label: str,
    stage_order: Sequence[str],
    principle_id_set: Set[str],
    policy: Dict[str, object],
) -> List[str]:
    issues = _validate_exception_entry_identity(
        profile,
        subjects=subjects,
        claims=claims,
        item_payload=item_payload,
        item_label=item_label,
        policy=policy,
    )
    issues.extend(
        _validate_exception_entry_stage_and_fields(
            item_payload,
            item_label=item_label,
            stage_order=stage_order,
            policy=policy,
        )
    )
    issues.extend(
        _validate_exception_entry_principles(
            item_payload,
            item_label=item_label,
            principle_id_set=principle_id_set,
        )
    )
    return issues


def _validate_exception_entry_identity(
    profile: Dict[str, object],
    *,
    subjects: Dict[str, Dict[str, object]],
    claims: Dict[str, Dict[str, object]],
    item_payload: Dict[str, object],
    item_label: str,
    policy: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    authored_subject_id = str(item_payload.get('subject_id') or '').strip()
    authored_claim_id = str(item_payload.get('claim_id') or '').strip()
    resolved_subject_id = _exception_subject_id(profile, item_payload)
    resolved_claim_id = _exception_claim_id(profile, item_payload)
    if policy.get('require_subject_id') is True and not authored_subject_id:
        issues.append(f'{item_label} must declare subject_id.')
    if policy.get('require_claim_id') is True and not authored_claim_id:
        issues.append(f'{item_label} must declare claim_id.')
    if authored_subject_id and authored_subject_id not in subjects:
        issues.append(f'{item_label} references unknown subject_id: {authored_subject_id}')
    if authored_claim_id and authored_claim_id not in claims:
        issues.append(f'{item_label} references unknown claim_id: {authored_claim_id}')
    if (
        authored_subject_id
        and authored_subject_id in subjects
        and authored_claim_id
        and authored_claim_id != resolved_claim_id
    ):
        issues.append(
            '{0} claim_id diverges from subject_id {1}: expected {2}, found {3}'.format(
                item_label,
                authored_subject_id,
                resolved_claim_id,
                authored_claim_id,
            )
        )
    if (
        policy.get('require_subject_id') is not True
        and policy.get('require_claim_id') is not True
        and not authored_subject_id
        and not authored_claim_id
    ):
        issues.append(f'{item_label} must declare subject_id or claim_id.')
    if (
        resolved_subject_id
        and not authored_subject_id
        and authored_claim_id
        and resolved_subject_id not in subjects
    ):
        issues.append(f'{item_label} projects to unknown subject_id: {resolved_subject_id}')
    return issues


def _validate_exception_entry_stage_and_fields(
    item_payload: Dict[str, object],
    *,
    item_label: str,
    stage_order: Sequence[str],
    policy: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    required_stage = str(item_payload.get('required_stage') or '').strip()
    if required_stage and required_stage not in stage_order:
        issues.append('{0} uses unknown required_stage: {1}'.format(item_label, required_stage))
    for field_name, policy_key in (
        ('owner', 'require_owner'),
        ('reason', 'require_reason'),
        ('created_utc', 'require_created_at'),
        ('expires_utc', 'require_expires_at'),
    ):
        if policy.get(policy_key) is True and not str(item_payload.get(field_name) or '').strip():
            issues.append(f'{item_label} must declare {field_name}.')
    return issues


def _validate_exception_entry_principles(
    item_payload: Dict[str, object],
    *,
    item_label: str,
    principle_id_set: Set[str],
) -> List[str]:
    issues: List[str] = []
    principle_ids = _string_list(item_payload.get('principle_ids'))
    for principle_id in principle_ids:
        if principle_id_set and principle_id not in principle_id_set:
            issues.append(
                '{0} references unknown principle_id: {1}'.format(item_label, principle_id)
            )
    if _string_list(item_payload.get('tool_backend_ids')) and not principle_ids:
        issues.append(f'{item_label} must declare principle_ids when tool_backend_ids are present.')
    return issues


def _match_scope(path_value: str, scope: str) -> bool:
    pattern = _normalize_governance_path(scope)
    if pattern == '.':
        return True
    if pattern.endswith('/**'):
        prefix = pattern[:-3].rstrip('/')
        return path_value == prefix or path_value.startswith(prefix + '/')
    regex = []
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if char == '*':
            if index + 1 < len(pattern) and pattern[index + 1] == '*':
                regex.append('.*')
                index += 2
                continue
            regex.append('[^/]*')
            index += 1
            continue
        if char == '?':
            regex.append('[^/]')
            index += 1
            continue
        if char in '.^$+{}[]|()':
            regex.append('\\' + char)
        else:
            regex.append(char)
        index += 1
    return re.match('^' + ''.join(regex) + '$', path_value) is not None


def _paths_match_any_scope(paths: Sequence[str], scopes: Sequence[str]) -> bool:
    if not scopes:
        return False
    return any(any(_match_scope(path_value, scope) for scope in scopes) for path_value in paths)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
