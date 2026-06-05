"""Native hot-path carrier decision records.

Responsibility: define carrier role decisions for native hot-path publication.
Usage: import from terminal hot-path proof-pack row producers and validation tests.
Boundary: value construction only; no provider execution, storage IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.proofs.hot_path.shared.constants import (
    HOT_PATH_CARRIER_DECISION_SCHEMA_VERSION,
)
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_text
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_tokens

# ============================================================================
# Public API
# ============================================================================


@frozen
class HotPathCarrierDecision:
    """One carrier role decision for native hot-path publication."""

    carrier_id: str
    carrier: str
    boundary: str
    selected_role: str
    same_host_memory_mapping: bool
    mutable: bool
    inline_metadata: bool
    strict_memmap_replacement: bool
    strengths: tuple[str, ...] = field(factory=tuple, converter=normalize_hot_path_tokens)
    limitations: tuple[str, ...] = field(factory=tuple, converter=normalize_hot_path_tokens)
    required_publication_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_hot_path_tokens,
    )
    deletion_test: str = ''

    def __attrs_post_init__(self) -> None:
        """Normalize carrier-decision scalar fields."""
        object.__setattr__(self, 'carrier_id', normalize_hot_path_text(self.carrier_id))
        object.__setattr__(self, 'carrier', normalize_hot_path_text(self.carrier))
        object.__setattr__(self, 'boundary', normalize_hot_path_text(self.boundary))
        object.__setattr__(self, 'selected_role', normalize_hot_path_text(self.selected_role))
        object.__setattr__(self, 'deletion_test', normalize_hot_path_text(self.deletion_test))

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly carrier-decision projection."""
        return {
            'schema_version': HOT_PATH_CARRIER_DECISION_SCHEMA_VERSION,
            'carrier_id': self.carrier_id,
            'carrier': self.carrier,
            'boundary': self.boundary,
            'selected_role': self.selected_role,
            'same_host_memory_mapping': self.same_host_memory_mapping,
            'mutable': self.mutable,
            'inline_metadata': self.inline_metadata,
            'strict_memmap_replacement': self.strict_memmap_replacement,
            'strengths': list(self.strengths),
            'limitations': list(self.limitations),
            'required_publication_refs': list(self.required_publication_refs),
            'deletion_test': self.deletion_test,
        }


def build_hot_path_carrier_decision(  # noqa: PLR0913
    *,
    carrier_id: str,
    carrier: str,
    boundary: str,
    selected_role: str,
    same_host_memory_mapping: bool,
    mutable: bool,
    inline_metadata: bool,
    strict_memmap_replacement: bool,
    strengths: object = None,
    limitations: object = None,
    required_publication_refs: object = None,
    deletion_test: str = '',
) -> HotPathCarrierDecision:
    """Build one normalized hot-path carrier decision."""
    return HotPathCarrierDecision(
        carrier_id=carrier_id,
        carrier=carrier,
        boundary=boundary,
        selected_role=selected_role,
        same_host_memory_mapping=same_host_memory_mapping,
        mutable=mutable,
        inline_metadata=inline_metadata,
        strict_memmap_replacement=strict_memmap_replacement,
        strengths=strengths or (),
        limitations=limitations or (),
        required_publication_refs=required_publication_refs or (),
        deletion_test=deletion_test,
    )
