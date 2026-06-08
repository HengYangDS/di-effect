"""Native hot-path carrier-candidate evaluation records.

Responsibility: record carrier fit against the governed hot publication contract.
Usage: import when building publication contracts and validation tests.
Boundary: value construction only; no benchmark execution, carrier IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.proofs.hot_path.shared.constants import (
    HOT_PATH_CARRIER_CANDIDATE_EVALUATION_SCHEMA_VERSION,
)
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_text
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_tokens

# ============================================================================
# Public API
# ============================================================================


@frozen
class HotPathCarrierCandidateEvaluation:
    """One carrier evaluation against the governed hot publication contract."""

    evaluation_id: str
    carrier_id: str
    candidate_role: str
    memory_sharing_fit: str
    metadata_fit: str
    refresh_fit: str
    selected_first_hot_carrier: bool
    strict_memmap_upper_replacement: bool
    selected_boundaries: tuple[str, ...] = field(factory=tuple, converter=normalize_hot_path_tokens)
    rejected_boundaries: tuple[str, ...] = field(factory=tuple, converter=normalize_hot_path_tokens)
    required_gates: tuple[str, ...] = field(factory=tuple, converter=normalize_hot_path_tokens)
    conclusion: str = ''

    def __attrs_post_init__(self) -> None:
        """Normalize carrier-candidate scalar fields."""
        object.__setattr__(self, 'evaluation_id', normalize_hot_path_text(self.evaluation_id))
        object.__setattr__(self, 'carrier_id', normalize_hot_path_text(self.carrier_id))
        object.__setattr__(self, 'candidate_role', normalize_hot_path_text(self.candidate_role))
        object.__setattr__(
            self,
            'memory_sharing_fit',
            normalize_hot_path_text(self.memory_sharing_fit),
        )
        object.__setattr__(self, 'metadata_fit', normalize_hot_path_text(self.metadata_fit))
        object.__setattr__(self, 'refresh_fit', normalize_hot_path_text(self.refresh_fit))
        object.__setattr__(self, 'conclusion', normalize_hot_path_text(self.conclusion))

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly carrier-candidate projection."""
        return {
            'schema_version': HOT_PATH_CARRIER_CANDIDATE_EVALUATION_SCHEMA_VERSION,
            'evaluation_id': self.evaluation_id,
            'carrier_id': self.carrier_id,
            'candidate_role': self.candidate_role,
            'memory_sharing_fit': self.memory_sharing_fit,
            'metadata_fit': self.metadata_fit,
            'refresh_fit': self.refresh_fit,
            'selected_first_hot_carrier': self.selected_first_hot_carrier,
            'strict_memmap_upper_replacement': self.strict_memmap_upper_replacement,
            'selected_boundaries': list(self.selected_boundaries),
            'rejected_boundaries': list(self.rejected_boundaries),
            'required_gates': list(self.required_gates),
            'conclusion': self.conclusion,
        }


def build_hot_path_carrier_candidate_evaluation(  # noqa: PLR0913
    *,
    evaluation_id: str,
    carrier_id: str,
    candidate_role: str,
    memory_sharing_fit: str,
    metadata_fit: str,
    refresh_fit: str,
    selected_first_hot_carrier: bool,
    strict_memmap_upper_replacement: bool,
    selected_boundaries: object = None,
    rejected_boundaries: object = None,
    required_gates: object = None,
    conclusion: str = '',
) -> HotPathCarrierCandidateEvaluation:
    """Build one normalized hot-path carrier-candidate evaluation."""
    return HotPathCarrierCandidateEvaluation(
        evaluation_id=evaluation_id,
        carrier_id=carrier_id,
        candidate_role=candidate_role,
        memory_sharing_fit=memory_sharing_fit,
        metadata_fit=metadata_fit,
        refresh_fit=refresh_fit,
        selected_first_hot_carrier=selected_first_hot_carrier,
        strict_memmap_upper_replacement=strict_memmap_upper_replacement,
        selected_boundaries=selected_boundaries or (),
        rejected_boundaries=rejected_boundaries or (),
        required_gates=required_gates or (),
        conclusion=conclusion,
    )
