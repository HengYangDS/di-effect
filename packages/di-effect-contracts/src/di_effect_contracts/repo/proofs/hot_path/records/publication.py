"""Native hot-path publication contract records.

Responsibility: define the terminal publication flow around carrier-specific hot payloads.
Usage: import from proof packs and validation.
Boundary: value construction only; no carrier IO, provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.proofs.hot_path.records.candidate_evaluations import (
    HotPathCarrierCandidateEvaluation,
)
from di_effect_contracts.repo.proofs.hot_path.records.consumer_observations import (
    HotPathConsumerObservation,
)
from di_effect_contracts.repo.proofs.hot_path.shared.constants import HOT_PATH_EVIDENCE_OUTPUTS
from di_effect_contracts.repo.proofs.hot_path.shared.constants import (
    HOT_PATH_PUBLICATION_CONTRACT_SCHEMA_VERSION,
)
from di_effect_contracts.repo.proofs.hot_path.shared.constants import HOT_PATH_PUBLICATION_FLOW
from di_effect_contracts.repo.proofs.hot_path.shared.constants import (
    HOT_PATH_PUBLICATION_REQUIRED_FIELDS,
)
from di_effect_contracts.repo.proofs.hot_path.shared.constants import HOT_PATH_REFRESH_GUARDS
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_text
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_tokens

# ============================================================================
# Public API
# ============================================================================


@frozen
class HotPathPublicationContract:
    """Terminal publication contract around a carrier-specific hot payload."""

    contract_id: str = 'hot-matrix-publication.terminal.v1'
    lowering_flow: tuple[str, ...] = HOT_PATH_PUBLICATION_FLOW
    required_fields: tuple[str, ...] = HOT_PATH_PUBLICATION_REQUIRED_FIELDS
    refresh_guards: tuple[str, ...] = HOT_PATH_REFRESH_GUARDS
    evidence_outputs: tuple[str, ...] = HOT_PATH_EVIDENCE_OUTPUTS
    consumer_observations: tuple[HotPathConsumerObservation, ...] = field(
        factory=tuple,
        converter=tuple,
    )
    carrier_candidate_evaluations: tuple[HotPathCarrierCandidateEvaluation, ...] = field(
        factory=tuple,
        converter=tuple,
    )

    def __attrs_post_init__(self) -> None:
        """Normalize publication-contract scalar fields."""
        object.__setattr__(self, 'contract_id', normalize_hot_path_text(self.contract_id))
        object.__setattr__(
            self,
            'lowering_flow',
            normalize_hot_path_tokens(self.lowering_flow),
        )
        object.__setattr__(
            self,
            'required_fields',
            normalize_hot_path_tokens(self.required_fields),
        )
        object.__setattr__(
            self,
            'refresh_guards',
            normalize_hot_path_tokens(self.refresh_guards),
        )
        object.__setattr__(
            self,
            'evidence_outputs',
            normalize_hot_path_tokens(self.evidence_outputs),
        )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly publication-contract projection."""
        return {
            'schema_version': HOT_PATH_PUBLICATION_CONTRACT_SCHEMA_VERSION,
            'contract_id': self.contract_id,
            'lowering_flow': list(self.lowering_flow),
            'required_fields': list(self.required_fields),
            'refresh_guards': list(self.refresh_guards),
            'evidence_outputs': list(self.evidence_outputs),
            'consumer_observations': [row.to_dict() for row in self.consumer_observations],
            'carrier_candidate_evaluations': [
                row.to_dict() for row in self.carrier_candidate_evaluations
            ],
        }


def build_hot_path_publication_contract(
    *,
    contract_id: str = 'hot-matrix-publication.terminal.v1',
    lowering_flow: Sequence[str] = HOT_PATH_PUBLICATION_FLOW,
    required_fields: Sequence[str] = HOT_PATH_PUBLICATION_REQUIRED_FIELDS,
    refresh_guards: Sequence[str] = HOT_PATH_REFRESH_GUARDS,
    evidence_outputs: Sequence[str] = HOT_PATH_EVIDENCE_OUTPUTS,
    consumer_observations: Sequence[HotPathConsumerObservation] = (),
    carrier_candidate_evaluations: Sequence[HotPathCarrierCandidateEvaluation] = (),
) -> HotPathPublicationContract:
    """Build one normalized hot-path publication contract."""
    return HotPathPublicationContract(
        contract_id=contract_id,
        lowering_flow=tuple(lowering_flow),
        required_fields=tuple(required_fields),
        refresh_guards=tuple(refresh_guards),
        evidence_outputs=tuple(evidence_outputs),
        consumer_observations=consumer_observations,
        carrier_candidate_evaluations=carrier_candidate_evaluations,
    )
