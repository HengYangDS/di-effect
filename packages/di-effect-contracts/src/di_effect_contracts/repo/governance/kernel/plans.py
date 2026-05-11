"""Governance-kernel plan contracts.

Responsibility: build normalized governance plans backed by governed transition contract rows.
Usage: import from governance effects after subject resolution and proof selection are complete.
Boundary: pure plan construction only; no runtime capability invocation, IO, proof execution, or
Chronicle persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_contracts.repo.transitions.contract.build import build_transition_contract

from .intents import GovernanceIntent
from .normalization import merge_token_rows
from .normalization import merge_token_values
from .normalization import normalize_reuse_decision
from .normalization import normalize_token_tuple
from .subjects import GovernanceSubject
from .subjects import coerce_governance_subjects

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernancePlan:
    """Normalized governance plan backed by a governed transition contract row."""

    intent: GovernanceIntent
    subjects: Tuple[GovernanceSubject, ...] = field(
        factory=tuple,
        converter=tuple,
    )
    transition_contract: MapBackend[str, object] = field(
        factory=map_backend,
        converter=map_backend,
    )
    proof_set_ids: Tuple[str, ...] = field(factory=tuple, converter=normalize_token_tuple)
    metadata: MapBackend[str, object] = field(factory=map_backend, converter=map_backend)


def build_governance_plan(
    intent: GovernanceIntent,
    subjects: Iterable[Union[GovernanceSubject, Mapping[str, object]]],
    *,
    reuse_decision: str = '',
    proof_set_ids: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> GovernancePlan:
    """Build a normalized governance plan from resolved subjects and proof ids."""
    subject_rows = coerce_governance_subjects(tuple(subjects))
    explicit_proof_ids = normalize_token_tuple(proof_set_ids)
    subject_proof_ids = merge_token_rows(subject.proof_set_ids for subject in subject_rows)
    selected_proof_ids = merge_token_values(explicit_proof_ids, subject_proof_ids)
    subject_ids = merge_token_values(
        intent.subject_ids,
        tuple(subject.subject_id for subject in subject_rows),
    )
    reuse_decision_value = normalize_reuse_decision(reuse_decision or intent.reuse_decision)
    transition_contract = build_transition_contract(
        stage=intent.stage,
        subject_ids=subject_ids,
        contract_ids=merge_token_rows(subject.contract_ids for subject in subject_rows),
        owner_surfaces=tuple(subject.owner_surface for subject in subject_rows),
        proof_set_ids=selected_proof_ids,
        reuse_decision=reuse_decision_value,
        reuse_decision_source='governance-effect' if reuse_decision_value else '',
        compaction_required=True if reuse_decision_value == 'extract' else None,
        verbs=intent.requested_verbs,
        inscription_refs=intent.inscription_refs,
    )
    return GovernancePlan(
        intent=intent,
        subjects=subject_rows,
        transition_contract=transition_contract,
        proof_set_ids=selected_proof_ids,
        metadata=metadata or {},
    )
