"""Native hot-path consumer-observation records.

Responsibility: record observed hot matrix consumer access patterns.
Usage: import when building publication contracts and validation tests.
Boundary: value construction only; no source inspection, carrier IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.proofs.hot_path.shared.constants import (
    HOT_PATH_CONSUMER_OBSERVATION_SCHEMA_VERSION,
)
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_text
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_tokens

# ============================================================================
# Public API
# ============================================================================


@frozen
class HotPathConsumerObservation:
    """One observed consumer pattern that the hot publication contract must serve."""

    observation_id: str
    source_ref: str
    observed_access: str
    consumer_boundary: str
    metadata_authority: str
    refresh_boundary: str
    carrier_refs: tuple[str, ...] = field(factory=tuple, converter=normalize_hot_path_tokens)
    required_publication_fields: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_hot_path_tokens,
    )
    conclusion: str = ''

    def __attrs_post_init__(self) -> None:
        """Normalize consumer-observation scalar fields."""
        object.__setattr__(self, 'observation_id', normalize_hot_path_text(self.observation_id))
        object.__setattr__(self, 'source_ref', normalize_hot_path_text(self.source_ref))
        object.__setattr__(self, 'observed_access', normalize_hot_path_text(self.observed_access))
        object.__setattr__(
            self,
            'consumer_boundary',
            normalize_hot_path_text(self.consumer_boundary),
        )
        object.__setattr__(
            self,
            'metadata_authority',
            normalize_hot_path_text(self.metadata_authority),
        )
        object.__setattr__(
            self,
            'refresh_boundary',
            normalize_hot_path_text(self.refresh_boundary),
        )
        object.__setattr__(self, 'conclusion', normalize_hot_path_text(self.conclusion))

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly consumer-observation projection."""
        return {
            'schema_version': HOT_PATH_CONSUMER_OBSERVATION_SCHEMA_VERSION,
            'observation_id': self.observation_id,
            'source_ref': self.source_ref,
            'observed_access': self.observed_access,
            'consumer_boundary': self.consumer_boundary,
            'metadata_authority': self.metadata_authority,
            'refresh_boundary': self.refresh_boundary,
            'carrier_refs': list(self.carrier_refs),
            'required_publication_fields': list(self.required_publication_fields),
            'conclusion': self.conclusion,
        }


def build_hot_path_consumer_observation(
    *,
    observation_id: str,
    source_ref: str,
    observed_access: str,
    consumer_boundary: str,
    metadata_authority: str,
    refresh_boundary: str,
    carrier_refs: object = None,
    required_publication_fields: object = None,
    conclusion: str = '',
) -> HotPathConsumerObservation:
    """Build one normalized hot-path consumer observation."""
    return HotPathConsumerObservation(
        observation_id=observation_id,
        source_ref=source_ref,
        observed_access=observed_access,
        consumer_boundary=consumer_boundary,
        metadata_authority=metadata_authority,
        refresh_boundary=refresh_boundary,
        carrier_refs=carrier_refs or (),
        required_publication_fields=required_publication_fields or (),
        conclusion=conclusion,
    )
