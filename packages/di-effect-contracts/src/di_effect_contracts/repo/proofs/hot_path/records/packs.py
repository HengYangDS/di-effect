"""Native hot-path proof-pack records.

Responsibility: define the bounded proof pack that ties hot-path shapes, benchmarks, carriers,
publication contracts, and envelopes together.
Usage: import from terminal architecture and future proof-pack projections.
Boundary: value construction only; no benchmark execution, provider IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.artifacts.envelopes import ArtifactEnvelope
from di_effect_contracts.repo.proofs.hot_path.records.carriers import HotPathCarrierDecision
from di_effect_contracts.repo.proofs.hot_path.records.matrices import HotPathBenchmarkObservation
from di_effect_contracts.repo.proofs.hot_path.records.matrices import HotPathRepresentativeShape
from di_effect_contracts.repo.proofs.hot_path.records.publication import HotPathPublicationContract
from di_effect_contracts.repo.proofs.hot_path.shared.constants import HOT_PATH_PROOF_SUPPORT_CLAIM
from di_effect_contracts.repo.proofs.hot_path.shared.constants import (
    NATIVE_HOT_PATH_PROOF_PACK_SCHEMA_VERSION,
)
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_text
from di_effect_contracts.repo.proofs.hot_path.shared.normalization import normalize_hot_path_tokens
from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend

# ============================================================================
# Public API
# ============================================================================


@frozen
class NativeHotPathProofPack:
    """Bounded target proof pack for native hot-path carrier roles."""

    proof_pack_id: str
    subject_ref: str
    support_claim: str = HOT_PATH_PROOF_SUPPORT_CLAIM
    alpha_consumer_count: int = 0
    poc_refs: tuple[str, ...] = field(factory=tuple, converter=normalize_hot_path_tokens)
    representative_shapes: tuple[HotPathRepresentativeShape, ...] = field(
        factory=tuple,
        converter=tuple,
    )
    benchmark_observations: tuple[HotPathBenchmarkObservation, ...] = field(
        factory=tuple,
        converter=tuple,
    )
    carrier_decisions: tuple[HotPathCarrierDecision, ...] = field(
        factory=tuple,
        converter=tuple,
    )
    publication_contract: HotPathPublicationContract = field(
        factory=HotPathPublicationContract,
    )
    envelope: ArtifactEnvelope | None = None
    unsupported_runtime_claims: 'MapBackend' = field(factory=map_backend, converter=map_backend)
    conclusions: tuple[str, ...] = field(factory=tuple, converter=normalize_hot_path_tokens)

    def __attrs_post_init__(self) -> None:
        """Normalize proof-pack scalar fields."""
        object.__setattr__(self, 'proof_pack_id', normalize_hot_path_text(self.proof_pack_id))
        object.__setattr__(self, 'subject_ref', normalize_hot_path_text(self.subject_ref))
        object.__setattr__(self, 'support_claim', normalize_hot_path_text(self.support_claim))

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly native hot-path proof-pack projection."""
        envelope_payload = self.envelope.to_dict() if self.envelope is not None else None
        return {
            'schema_version': NATIVE_HOT_PATH_PROOF_PACK_SCHEMA_VERSION,
            'proof_pack_id': self.proof_pack_id,
            'subject_ref': self.subject_ref,
            'support_claim': self.support_claim,
            'alpha_consumer_count': self.alpha_consumer_count,
            'poc_refs': list(self.poc_refs),
            'representative_shapes': [row.to_dict() for row in self.representative_shapes],
            'benchmark_observations': [row.to_dict() for row in self.benchmark_observations],
            'carrier_decisions': [row.to_dict() for row in self.carrier_decisions],
            'publication_contract': self.publication_contract.to_dict(),
            'envelope': envelope_payload,
            'unsupported_runtime_claims': self.unsupported_runtime_claims.to_dict(),
            'conclusions': list(self.conclusions),
        }


def build_native_hot_path_proof_pack(  # noqa: PLR0913
    *,
    proof_pack_id: str,
    subject_ref: str,
    support_claim: str = HOT_PATH_PROOF_SUPPORT_CLAIM,
    alpha_consumer_count: int,
    poc_refs: object = None,
    representative_shapes: Sequence[HotPathRepresentativeShape] = (),
    benchmark_observations: Sequence[HotPathBenchmarkObservation] = (),
    carrier_decisions: Sequence[HotPathCarrierDecision] = (),
    publication_contract: HotPathPublicationContract | None = None,
    envelope: ArtifactEnvelope | None = None,
    unsupported_runtime_claims: Mapping[str, object] | None = None,
    conclusions: object = None,
) -> NativeHotPathProofPack:
    """Build one normalized native hot-path proof pack."""
    return NativeHotPathProofPack(
        proof_pack_id=proof_pack_id,
        subject_ref=subject_ref,
        support_claim=support_claim,
        alpha_consumer_count=alpha_consumer_count,
        poc_refs=poc_refs or (),
        representative_shapes=representative_shapes,
        benchmark_observations=benchmark_observations,
        carrier_decisions=carrier_decisions,
        publication_contract=publication_contract or HotPathPublicationContract(),
        envelope=envelope,
        unsupported_runtime_claims=unsupported_runtime_claims or {},
        conclusions=conclusions or (),
    )
