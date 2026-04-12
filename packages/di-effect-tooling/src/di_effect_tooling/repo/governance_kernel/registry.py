"""Principle-registry helpers for the governance kernel.

Responsibility: Load and validate principle and vocabulary registry payloads.
Usage: Import from governance-kernel wrappers and inventory/reporting helpers.
Boundary: Read repo-meta registries and validate structure only; no graph compilation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.root import repo_root

from .pivots import load_governance_kernel_profile
from .support import _claims_payload
from .support import _construction_sets_payload
from .support import _load_bootstrap_payload
from .support import _load_toml_dict
from .support import _mapping
from .support import _proof_sets_payload
from .support import _run_bootstrap_validation
from .support import _stage_leq
from .support import _stage_order
from .support import _string_list
from .support import _subject_ids_for_profile_claim_ids
from .support import _subjects_payload
from .support import _table_sequence

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GOVERNANCE_PRINCIPLES_PATH',
    'GOVERNANCE_VOCABULARY_PATH',
    'load_governance_principles',
    'load_governance_vocabulary',
    'validate_governance_principle_registry',
]

# ============================================================================
# Types and Constants
# ============================================================================

GOVERNANCE_PRINCIPLES_PATH = Path('.config/tooling/repo/meta/principles.toml')
GOVERNANCE_VOCABULARY_PATH = Path('.config/tooling/repo/meta/vocabulary.toml')

# ============================================================================
# Public API
# ============================================================================


def load_governance_principles(
    root: Optional[Path] = None,
    *,
    profile: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Load the governance principle registry."""
    path = _resolve_principle_registry_path(root, profile, key='principles_path')
    return _load_toml_dict(path, label='Governance principle registry')


def load_governance_vocabulary(
    root: Optional[Path] = None,
    *,
    profile: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Load the governance terminology registry."""
    path = _resolve_principle_registry_path(root, profile, key='vocabulary_path')
    return _load_toml_dict(path, label='Governance vocabulary registry')


def validate_governance_principle_registry(
    root: Optional[Path] = None,
    *,
    load_governance_kernel_profile_fn: Callable[[Optional[Path]], Dict[str, object]] = (
        load_governance_kernel_profile
    ),
    load_governance_principles_fn: Callable[..., Dict[str, object]] = load_governance_principles,
    load_governance_vocabulary_fn: Callable[..., Dict[str, object]] = load_governance_vocabulary,
) -> List[str]:
    """Validate principle and vocabulary registry structure."""
    issues: List[str] = []
    profile = _load_bootstrap_payload(
        issues,
        'kernel registry load',
        load_governance_kernel_profile_fn,
        root,
    )
    if profile is None:
        return issues
    principles_payload = _load_bootstrap_payload(
        issues,
        'principle registry load',
        lambda resolved_root: load_governance_principles_fn(resolved_root, profile=profile),
        root,
    )
    vocabulary_payload = _load_bootstrap_payload(
        issues,
        'vocabulary registry load',
        lambda resolved_root: load_governance_vocabulary_fn(resolved_root, profile=profile),
        root,
    )
    if principles_payload is None or vocabulary_payload is None:
        return issues
    issues.extend(
        _run_bootstrap_validation(
            'principle registry validation',
            _validate_principle_registry_structure,
            profile,
            principles_payload,
            vocabulary_payload,
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_principle_registry_path(
    root: Optional[Path],
    profile: Optional[Dict[str, object]],
    *,
    key: str,
) -> Path:
    base = root or repo_root()
    resolved_profile = profile or load_governance_kernel_profile(base)
    rel_path = Path(_principle_registry_config(resolved_profile)[key])
    return (base / rel_path).resolve()


def _principle_registry_config(profile: Dict[str, object]) -> Dict[str, str]:
    payload = _mapping(profile.get('principle_registry'), label='principle_registry')
    principles_path = str(payload.get('principles_path') or '').strip()
    vocabulary_path = str(payload.get('vocabulary_path') or '').strip()
    if not principles_path:
        raise TypeError('principle_registry.principles_path must be non-empty.')
    if not vocabulary_path:
        raise TypeError('principle_registry.vocabulary_path must be non-empty.')
    return {
        'principles_path': principles_path,
        'vocabulary_path': vocabulary_path,
    }


def _principle_items(payload: Dict[str, object]) -> Tuple[Tuple[str, Dict[str, object]], ...]:
    items = _table_sequence(payload.get('principle'), label='principle registry principle')
    return tuple((str(item.get('id') or '').strip(), item) for item in items)


def _principles_payload(payload: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    return {principle_id: item for principle_id, item in _principle_items(payload) if principle_id}


def _principle_ids_in_order(payload: Dict[str, object]) -> Tuple[str, ...]:
    return tuple(principle_id for principle_id, _item in _principle_items(payload) if principle_id)


def _governed_subject_ids(
    profile: Dict[str, object],
    principle_entry: Dict[str, object],
) -> List[str]:
    governed_subject_ids = list(_string_list(principle_entry.get('governed_subject_ids')))
    if governed_subject_ids:
        return governed_subject_ids
    return _subject_ids_for_profile_claim_ids(
        profile, _string_list(principle_entry.get('governed_claims'))
    )


def _governed_claim_ids(
    profile: Dict[str, object],
    principle_entry: Dict[str, object],
) -> List[str]:
    governed_claim_ids = list(_string_list(principle_entry.get('governed_claims')))
    if governed_claim_ids:
        return governed_claim_ids
    return _project_claim_ids_for_subject_ids(
        profile,
        _governed_subject_ids(profile, principle_entry),
    )


def _coverage_required_subject_ids(
    profile: Dict[str, object],
    coverage: Dict[str, object],
) -> List[str]:
    required_subject_ids = list(_string_list(coverage.get('required_subject_ids')))
    if required_subject_ids:
        return required_subject_ids
    return _subject_ids_for_profile_claim_ids(
        profile, _string_list(coverage.get('required_claim_ids'))
    )


def _coverage_required_claim_ids(
    profile: Dict[str, object],
    coverage: Dict[str, object],
) -> List[str]:
    required_claim_ids = list(_string_list(coverage.get('required_claim_ids')))
    if required_claim_ids:
        return required_claim_ids
    return _project_claim_ids_for_subject_ids(
        profile,
        _coverage_required_subject_ids(profile, coverage),
    )


def _selected_principle_ids(
    profile: Dict[str, object],
    subject_ids: Sequence[str],
    stage: str,
    principles_payload: Dict[str, object],
) -> List[str]:
    stage_order = _stage_order(profile)
    touched_subject_ids = set(subject_ids)
    selected: List[str] = []
    for principle_id, principle_payload in _principle_items(principles_payload):
        if not principle_id:
            continue
        earliest = str(principle_payload.get('earliest_stage') or '').strip()
        if earliest not in stage_order or not _stage_leq(stage_order, earliest, stage):
            continue
        governed_subject_ids = set(_governed_subject_ids(profile, principle_payload))
        if governed_subject_ids.intersection(touched_subject_ids):
            selected.append(principle_id)
    return selected


def _validate_principle_registry_config(profile: Dict[str, object]) -> List[str]:
    try:
        _principle_registry_config(profile)
    except Exception as exc:  # noqa: BLE001 - validation should return issues
        return [str(exc)]
    return []


def _validate_principle_registry_structure(
    profile: Dict[str, object],
    principles_payload: Dict[str, object],
    vocabulary_payload: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    claims = _claims_payload(profile)
    subjects = _subjects_payload(profile)
    proof_sets = _proof_sets_payload(profile)
    construction_sets = _construction_sets_payload(profile)
    stage_order = _stage_order(profile)
    policy = _mapping(principles_payload.get('policy'), label='principles.policy')
    principle_items = _principle_items(principles_payload)
    if policy.get('single_registry') is not True:
        issues.append('principles.policy.single_registry must be true.')
    if not principle_items:
        issues.append('principle registry must declare at least one [[principle]] entry.')
    issues.extend(_validate_unique_ids(principle_items, label='principle'))
    for principle_id, principle_entry in principle_items:
        issues.extend(
            _validate_principle_entry(
                profile,
                principle_id,
                principle_entry,
                policy=policy,
                subjects=subjects,
                claims=claims,
                proof_sets=proof_sets,
                construction_sets=construction_sets,
                stage_order=stage_order,
            )
        )
    issues.extend(_validate_vocabulary_registry_structure(vocabulary_payload))
    return issues


def _validate_principle_entry(
    profile: Dict[str, object],
    principle_id: str,
    principle_entry: Dict[str, object],
    *,
    policy: Dict[str, object],
    subjects: Dict[str, Dict[str, object]],
    claims: Dict[str, Dict[str, object]],
    proof_sets: Dict[str, Dict[str, object]],
    construction_sets: Dict[str, Dict[str, object]],
    stage_order: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    if not principle_id:
        return ['principle entry must declare a non-empty id.']
    issues.extend(_validate_principle_identity(principle_id, principle_entry, stage_order))
    issues.extend(_validate_principle_required_fields(principle_id, principle_entry, policy))
    issues.extend(
        _validate_principle_references(
            principle_id,
            _string_list(principle_entry.get('governed_subject_ids')),
            available=subjects,
            reference_label='subject',
            required=policy.get('require_governed_subject_ids') is True,
        )
    )
    issues.extend(
        _validate_principle_references(
            principle_id,
            _string_list(principle_entry.get('governed_claims')),
            available=claims,
            reference_label='claim',
            required=False,
        )
    )
    issues.extend(
        _validate_principle_projection_consistency(profile, principle_id, principle_entry)
    )
    issues.extend(
        _validate_principle_references(
            principle_id,
            _string_list(principle_entry.get('blocking_proof_sets')),
            available=proof_sets,
            reference_label='blocking proof set',
            required=policy.get('require_blocking_proof_sets') is True,
        )
    )
    issues.extend(
        _validate_principle_references(
            principle_id,
            _string_list(principle_entry.get('full_proof_sets')),
            available=proof_sets,
            reference_label='full proof set',
            required=policy.get('require_full_proof_sets') is True,
        )
    )
    issues.extend(
        _validate_principle_references(
            principle_id,
            _string_list(principle_entry.get('construction_sets')),
            available=construction_sets,
            reference_label='construction set',
            required=False,
        )
    )
    return issues


def _validate_principle_identity(
    principle_id: str,
    principle_entry: Dict[str, object],
    stage_order: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    if not str(principle_entry.get('kind') or '').strip():
        issues.append(f'principle {principle_id} must declare kind.')
    if not str(principle_entry.get('owner') or '').strip():
        issues.append(f'principle {principle_id} must declare owner.')
    if not str(principle_entry.get('invariant') or '').strip():
        issues.append(f'principle {principle_id} must declare invariant.')
    earliest = str(principle_entry.get('earliest_stage') or '').strip()
    if earliest not in stage_order:
        issues.append(f'principle {principle_id} uses unknown earliest_stage: {earliest}')
    return issues


def _validate_principle_required_fields(
    principle_id: str,
    principle_entry: Dict[str, object],
    policy: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    if policy.get('require_truth_refs') is True and not _string_list(
        principle_entry.get('truth_refs')
    ):
        issues.append(f'principle {principle_id} must declare truth_refs.')
    if policy.get('require_telemetry_keys') is True and not _string_list(
        principle_entry.get('telemetry_keys')
    ):
        issues.append(f'principle {principle_id} must declare telemetry_keys.')
    if (
        policy.get('require_exception_policy') is True
        and not str(principle_entry.get('exception_policy') or '').strip()
    ):
        issues.append(f'principle {principle_id} must declare exception_policy.')
    if policy.get('require_tool_backends') is True and not _string_list(
        principle_entry.get('tool_backends')
    ):
        issues.append(f'principle {principle_id} must declare tool_backends.')
    return issues


def _validate_principle_projection_consistency(
    profile: Dict[str, object],
    principle_id: str,
    principle_entry: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    authored_subject_ids = list(_string_list(principle_entry.get('governed_subject_ids')))
    authored_claim_ids = list(_string_list(principle_entry.get('governed_claims')))
    if authored_subject_ids and authored_claim_ids:
        projected_claim_ids = _project_claim_ids_for_subject_ids(profile, authored_subject_ids)
        if projected_claim_ids != authored_claim_ids:
            issues.append(
                'principle {0} governed_claims diverge from governed_subject_ids.'.format(
                    principle_id
                )
            )
    return issues


def _validate_principle_references(
    principle_id: str,
    references: Sequence[str],
    *,
    available: Dict[str, Dict[str, object]],
    reference_label: str,
    required: bool,
) -> List[str]:
    issues: List[str] = []
    if required and not references:
        issues.append(f'principle {principle_id} must declare at least one {reference_label}.')
        return issues
    for reference_id in references:
        if reference_id not in available:
            issues.append(
                f'principle {principle_id} references unknown {reference_label}: {reference_id}'
            )
    return issues


def _project_claim_ids_for_subject_ids(
    profile: Dict[str, object],
    subject_ids: Sequence[str],
) -> List[str]:
    subjects = _subjects_payload(profile)
    claims = _claims_payload(profile)
    ordered_claim_ids: List[str] = []
    seen = set()
    for subject_id in subject_ids:
        subject_token = str(subject_id or '').strip()
        if not subject_token:
            continue
        claim_id = str(subjects.get(subject_token, {}).get('claim_id') or '').strip()
        if not claim_id:
            continue
        if claim_id not in claims or claim_id in seen:
            continue
        seen.add(claim_id)
        ordered_claim_ids.append(claim_id)
    return ordered_claim_ids


def _validate_unique_ids(
    items: Sequence[Tuple[str, Dict[str, object]]],
    *,
    label: str,
) -> List[str]:
    issues: List[str] = []
    seen: Set[str] = set()
    for item_id, _item in items:
        if not item_id:
            continue
        if item_id in seen:
            issues.append(f'duplicate {label} id: {item_id}')
            continue
        seen.add(item_id)
    return issues


def _validate_vocabulary_registry_structure(vocabulary_payload: Dict[str, object]) -> List[str]:
    issues: List[str] = []
    policy = _mapping(vocabulary_payload.get('policy'), label='vocabulary.policy')
    preferred_terms = _table_sequence(
        vocabulary_payload.get('preferred_term'),
        label='vocabulary preferred_term',
    )
    translation_pairs = _table_sequence(
        vocabulary_payload.get('translation_pair'),
        label='vocabulary translation_pair',
    )
    if policy.get('require_preferred_terms') is True and not preferred_terms:
        issues.append('vocabulary registry must declare at least one [[preferred_term]] entry.')
    if policy.get('translation_pairs_required') is True and not translation_pairs:
        issues.append('vocabulary registry must declare at least one [[translation_pair]] entry.')
    issues.extend(
        _validate_unique_ids(
            tuple((str(item.get('id') or '').strip(), item) for item in preferred_terms),
            label='preferred_term',
        )
    )
    issues.extend(_validate_preferred_terms(preferred_terms))
    issues.extend(_validate_translation_pairs(translation_pairs))
    return issues


def _validate_preferred_terms(preferred_terms: Sequence[Dict[str, object]]) -> List[str]:
    issues: List[str] = []
    for item in preferred_terms:
        term_id = str(item.get('id') or '').strip() or '<missing>'
        if not str(item.get('term') or '').strip():
            issues.append(f'preferred_term {term_id} must declare term.')
        if not str(item.get('scope') or '').strip():
            issues.append(f'preferred_term {term_id} must declare scope.')
        if not str(item.get('description') or '').strip():
            issues.append(f'preferred_term {term_id} must declare description.')
    return issues


def _validate_translation_pairs(translation_pairs: Sequence[Dict[str, object]]) -> List[str]:
    issues: List[str] = []
    for index, item in enumerate(translation_pairs):
        label_id = str(item.get('source') or '').strip() or f'#{index}'
        if not str(item.get('source') or '').strip():
            issues.append(f'translation_pair {label_id} must declare source.')
        if not str(item.get('target') or '').strip():
            issues.append(f'translation_pair {label_id} must declare target.')
        if not str(item.get('scope') or '').strip():
            issues.append(f'translation_pair {label_id} must declare scope.')
        if not str(item.get('description') or '').strip():
            issues.append(f'translation_pair {label_id} must declare description.')
    return issues
