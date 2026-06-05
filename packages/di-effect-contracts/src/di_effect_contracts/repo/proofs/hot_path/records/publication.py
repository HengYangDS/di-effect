"""Native hot-path publication contract records.

Responsibility: define the terminal publication flow around carrier-specific hot payloads.
Usage: import from proof packs and validation.
Boundary: value construction only; no carrier IO, provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import frozen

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
        }
