"""Principle-coverage validation helpers for the governance kernel.

Responsibility: Validate principle coverage closure across claims, proofs, and exceptions.
Usage: Import from governance-kernel wrappers and bootstrap validation.
Boundary: Evaluate loaded profile/registry/exception payloads only; no file mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import List
from typing import Sequence
from typing import Set

from .pivots import load_governance_kernel_profile
from .registry import _coverage_required_claim_ids
from .registry import _coverage_required_subject_ids
from .registry import _governed_claim_ids
from .registry import _governed_subject_ids
from .registry import _principle_items
from .registry import _principles_payload
from .registry import load_governance_principles
from .support import _claims_payload
from .support import _load_bootstrap_payload
from .support import _mapping
from .support import _proof_sets_payload
from .support import _run_bootstrap_validation
from .support import _stage_order
from .support import _string_list
from .support import _subjects_payload
from .support import load_governance_kernel_exceptions

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'validate_governance_principle_coverage',
]

# ============================================================================
# Public API
# ============================================================================


def validate_governance_principle_coverage(
    root=None,
    *,
    load_governance_kernel_profile_fn: Callable[[object], Dict[str, object]] = (
        load_governance_kernel_profile
    ),
    load_governance_kernel_exceptions_fn: Callable[[object], Dict[str, object]] = (
        load_governance_kernel_exceptions
    ),
    load_governance_principles_fn: Callable[..., Dict[str, object]] = load_governance_principles,
) -> List[str]:
    """Validate principle coverage closure across claims, proofs, and exceptions."""
    issues: List[str] = []
    profile = _load_bootstrap_payload(
        issues,
        'kernel registry load',
        load_governance_kernel_profile_fn,
        root,
    )
    exceptions_payload = _load_bootstrap_payload(
        issues,
        'kernel exceptions load',
        load_governance_kernel_exceptions_fn,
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
    if principles_payload is None:
        return issues
    issues.extend(
        _run_bootstrap_validation(
            'principle coverage validation',
            _validate_principle_coverage,
            profile,
            principles_payload,
            exceptions_payload or {},
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_principle_coverage(
    profile: Dict[str, object],
    principles_payload: Dict[str, object],
    exceptions_payload: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    stage_order = _stage_order(profile)
    claims = _claims_payload(profile)
    subjects = _subjects_payload(profile)
    proof_sets = _proof_sets_payload(profile)
    coverage = _mapping(principles_payload.get('coverage'), label='principles.coverage')
    principle_items = _principle_items(principles_payload)
    principles = _principles_payload(principles_payload)
    for principle_id in _string_list(coverage.get('required_principle_ids')):
        if principle_id not in principles:
            issues.append(
                f'principles.coverage references unknown required principle: {principle_id}'
            )
    covered_claims: Set[str] = set()
    covered_subjects: Set[str] = set()
    for principle_id, principle_entry in principle_items:
        governed_claim_ids = _governed_claim_ids(profile, principle_entry)
        covered_claims.update(governed_claim_ids)
        covered_subjects.update(_governed_subject_ids(profile, principle_entry))
        blocking_proof_ids = _string_list(principle_entry.get('blocking_proof_sets'))
        full_proof_ids = _string_list(principle_entry.get('full_proof_sets'))
        if not principle_id:
            continue
        issues.extend(
            _validate_principle_stage_order(
                principle_id,
                stage_order=stage_order,
                proof_sets=proof_sets,
                blocking_proof_ids=blocking_proof_ids,
                full_proof_ids=full_proof_ids,
            )
        )
    for claim_id in _coverage_required_claim_ids(profile, coverage):
        if claim_id not in claims:
            issues.append(f'principles.coverage references unknown required claim: {claim_id}')
            continue
        if claim_id not in covered_claims:
            issues.append(f'principles.coverage required claim is not covered: {claim_id}')
    issues.extend(
        _validate_required_subject_coverage(
            profile=profile,
            coverage=coverage,
            subjects=subjects,
            covered_subjects=covered_subjects,
        )
    )
    issues.extend(_validate_exception_principle_refs(principles, exceptions_payload))
    return issues


def _validate_required_subject_coverage(
    *,
    profile: Dict[str, object],
    coverage: Dict[str, object],
    subjects: Dict[str, Dict[str, object]],
    covered_subjects: Set[str],
) -> List[str]:
    issues: List[str] = []
    known_subject_ids = set(subjects)
    for subject_id in _coverage_required_subject_ids(profile, coverage):
        if subject_id not in known_subject_ids:
            issues.append(f'principles.coverage references unknown required subject: {subject_id}')
            continue
        if subject_id not in covered_subjects:
            issues.append(f'principles.coverage required subject is not covered: {subject_id}')
    return issues


def _validate_principle_stage_order(
    principle_id: str,
    *,
    stage_order: Sequence[str],
    proof_sets: Dict[str, Dict[str, object]],
    blocking_proof_ids: Sequence[str],
    full_proof_ids: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    if not blocking_proof_ids or not full_proof_ids:
        return issues
    blocking_stages = [
        stage_order.index(str(proof_sets[proof_id].get('earliest_stage') or ''))
        for proof_id in blocking_proof_ids
        if proof_id in proof_sets
        and str(proof_sets[proof_id].get('earliest_stage') or '') in stage_order
    ]
    full_stages = [
        stage_order.index(str(proof_sets[proof_id].get('earliest_stage') or ''))
        for proof_id in full_proof_ids
        if proof_id in proof_sets
        and str(proof_sets[proof_id].get('earliest_stage') or '') in stage_order
    ]
    if blocking_stages and full_stages and max(blocking_stages) > min(full_stages):
        issues.append(
            'principle {0} has full proof stages earlier than blocking proof stages.'.format(
                principle_id
            )
        )
    return issues


def _validate_exception_principle_refs(
    principles: Dict[str, Dict[str, object]],
    exceptions_payload: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    backend_ids_by_principle = {
        principle_id: set(_string_list(principle_entry.get('tool_backends')))
        for principle_id, principle_entry in principles.items()
    }
    known_backend_ids = (
        set().union(*backend_ids_by_principle.values()) if backend_ids_by_principle else set()
    )

    example_entry = exceptions_payload.get('example_entry')
    if isinstance(example_entry, dict):
        issues.extend(
            _validate_exception_entry_refs(
                principles=principles,
                backend_ids_by_principle=backend_ids_by_principle,
                known_backend_ids=known_backend_ids,
                entry_label='exceptions.example_entry',
                item_payload=_mapping(example_entry, label='exceptions.example_entry'),
            )
        )
    raw_entries = exceptions_payload.get('entries')
    if not isinstance(raw_entries, list):
        return issues
    for item in raw_entries:
        if not isinstance(item, dict):
            continue
        item_payload = _mapping(item, label='exceptions.entries')
        issues.extend(
            _validate_exception_entry_refs(
                principles=principles,
                backend_ids_by_principle=backend_ids_by_principle,
                known_backend_ids=known_backend_ids,
                entry_label='exception entry {0}'.format(
                    str(item_payload.get('id') or '<missing>')
                ),
                item_payload=item_payload,
            )
        )
    return issues


def _validate_exception_entry_refs(
    *,
    principles: Dict[str, Dict[str, object]],
    backend_ids_by_principle: Dict[str, Set[str]],
    known_backend_ids: Set[str],
    entry_label: str,
    item_payload: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    principle_ids = list(_string_list(item_payload.get('principle_ids')))
    for principle_id in principle_ids:
        if principle_id not in principles:
            issues.append(
                '{0} references unknown principle_id: {1}'.format(entry_label, principle_id)
            )
    issues.extend(
        _validate_exception_backend_refs(
            backend_ids_by_principle=backend_ids_by_principle,
            known_backend_ids=known_backend_ids,
            entry_label=entry_label,
            principle_ids=principle_ids,
            backend_ids=list(_string_list(item_payload.get('tool_backend_ids'))),
        )
    )
    return issues


def _validate_exception_backend_refs(
    *,
    backend_ids_by_principle: Dict[str, Set[str]],
    known_backend_ids: Set[str],
    entry_label: str,
    principle_ids: Sequence[str],
    backend_ids: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    if not backend_ids:
        return issues
    if not principle_ids:
        issues.append(
            f'{entry_label} must declare principle_ids when tool_backend_ids are present.'
        )
        return issues
    for backend_id in backend_ids:
        if backend_id not in known_backend_ids:
            issues.append(f'{entry_label} references unknown tool_backend_id: {backend_id}')
            continue
        if not any(
            backend_id in backend_ids_by_principle.get(principle_id, set())
            for principle_id in principle_ids
        ):
            issues.append(
                '{0} references tool_backend_id not governed by linked principle_ids: {1}'.format(
                    entry_label,
                    backend_id,
                )
            )
    return issues
