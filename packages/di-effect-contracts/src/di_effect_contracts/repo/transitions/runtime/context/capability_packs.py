"""Capability pack contract projection.

Responsibility: project capability transition pack manifests into one authoring/runtime contract.
Usage: import from catalog, readiness, and capability profile tooling before exposing pack support.
Boundary: contract projection only; no provider execution, proof IO, persistence, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_contracts.repo.transitions.runtime.context.profiles import (
    coerce_transition_pack_manifest,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)

# ============================================================================
# Types and Constants
# ============================================================================

CAPABILITY_PACK_CONTRACT_SCHEMA_VERSION = 'di-effect.capability-pack-contract.v1'
CAPABILITY_PACK_CONTRACT_SCOPE = 'current-lts-capability-authoring-contract'
CAPABILITY_RAIL = 'capability'
PROVIDER_NEUTRAL_RUNTIME_PLAN_BOUNDARY = 'provider-neutral-transition-plan'
LOCAL_FILESYSTEM_CLOSURE = 'local-filesystem'
CAPABILITY_AUTHORING_STAGES = (
    'declare',
    'compose',
    'validate',
    'evidence',
    'lower-runtime-plan',
)
_DEFAULT_COMPOSITION_REFS = (
    'di_effect_contracts.repo.transitions.runtime.context.profiles.TransitionPackManifest',
    'di_effect_contracts.repo.transitions.runtime.context.profiles.TransitionProfile',
)
_DEFAULT_VALIDATION_REFS = (
    'di-effect repo transition profile-check',
    'di-effect repo transition readiness --capsule --rail capability',
)
_DEFAULT_DOWNSTREAM_BOUNDARIES = (
    'provider-execution',
    'provider-persistence',
    'target-data-engine',
    'target-scheduler',
    'metadata-portal',
    'lineage-system',
    'model-registry',
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class CapabilityPackContract:
    """Authoring and runtime contract for one current-LTS capability pack."""

    contract_id: str
    pack_id: str
    rail: str = CAPABILITY_RAIL
    subject_kinds: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    contract_ids: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    owner_surfaces: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    entrypoint_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    effect_levels: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    supported_modes: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    required_profile_fields: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    optional_profile_fields: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    proof_set_ids: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    evidence_sink_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    authoring_stages: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    composition_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    validation_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    runtime_plan_lowering_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    unsupported_actions: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    downstream_boundaries: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    runtime_plan_boundary: str = PROVIDER_NEUTRAL_RUNTIME_PLAN_BOUNDARY
    current_lts_closure: str = LOCAL_FILESYSTEM_CLOSURE
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize identity and enforce capability rail ownership."""
        pack_id = normalize_transition_runtime_text(self.pack_id) or 'pack.default'
        rail = normalize_transition_runtime_text(self.rail).lower() or CAPABILITY_RAIL
        if rail != CAPABILITY_RAIL:
            message = f'capability pack contract requires capability rail: {rail}'
            raise ValueError(message)
        object.__setattr__(self, 'pack_id', pack_id)
        object.__setattr__(self, 'rail', rail)
        object.__setattr__(
            self,
            'contract_id',
            normalize_transition_runtime_text(self.contract_id)
            or capability_pack_contract_id(pack_id),
        )
        object.__setattr__(
            self,
            'runtime_plan_boundary',
            normalize_transition_runtime_text(self.runtime_plan_boundary)
            or PROVIDER_NEUTRAL_RUNTIME_PLAN_BOUNDARY,
        )
        object.__setattr__(
            self,
            'current_lts_closure',
            normalize_transition_runtime_text(self.current_lts_closure) or LOCAL_FILESYSTEM_CLOSURE,
        )
        if not self.authoring_stages:
            object.__setattr__(self, 'authoring_stages', CAPABILITY_AUTHORING_STAGES)
        if not self.composition_refs:
            object.__setattr__(self, 'composition_refs', _DEFAULT_COMPOSITION_REFS)
        if not self.validation_refs:
            object.__setattr__(self, 'validation_refs', _DEFAULT_VALIDATION_REFS)
        if not self.runtime_plan_lowering_refs:
            object.__setattr__(
                self,
                'runtime_plan_lowering_refs',
                (self.runtime_plan_boundary,),
            )

    def to_dict(self) -> dict:
        """Return a JSON-friendly capability pack contract projection."""
        return {
            'schema_version': CAPABILITY_PACK_CONTRACT_SCHEMA_VERSION,
            'scope': CAPABILITY_PACK_CONTRACT_SCOPE,
            'contract_id': self.contract_id,
            'pack_id': self.pack_id,
            'rail': self.rail,
            'status': capability_pack_contract_status(self),
            'subject_kinds': list(self.subject_kinds),
            'contract_ids': list(self.contract_ids),
            'runtime_plan_boundary': self.runtime_plan_boundary,
            'current_lts_closure': self.current_lts_closure,
            'authoring_contract': {
                'required_profile_fields': list(self.required_profile_fields),
                'optional_profile_fields': list(self.optional_profile_fields),
                'supported_modes': list(self.supported_modes),
                'effect_levels': list(self.effect_levels),
                'subject_kinds': list(self.subject_kinds),
                'proof_set_ids': list(self.proof_set_ids),
                'evidence_sink_refs': list(self.evidence_sink_refs),
                'runtime_plan_lowering_refs': list(self.runtime_plan_lowering_refs),
            },
            'authoring_flow': {
                'stages': list(self.authoring_stages),
                'composition_refs': list(self.composition_refs),
                'validation_refs': list(self.validation_refs),
                'proof_set_ids': list(self.proof_set_ids),
                'evidence_sink_refs': list(self.evidence_sink_refs),
                'runtime_plan_lowering_refs': list(self.runtime_plan_lowering_refs),
            },
            'owned_semantics': {
                'owner_surfaces': list(self.owner_surfaces),
                'entrypoint_refs': list(self.entrypoint_refs),
            },
            'proof_set_ids': list(self.proof_set_ids),
            'evidence_sink_refs': list(self.evidence_sink_refs),
            'unsupported_actions': list(self.unsupported_actions),
            'downstream_boundaries': list(self.downstream_boundaries),
            'metadata': self.metadata.to_dict(),
        }


def build_capability_pack_contract(
    pack_manifest: object,
    *,
    contract_id: str = '',
    downstream_boundaries: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> CapabilityPackContract:
    """Build one capability pack contract from a transition pack manifest."""
    manifest = coerce_transition_pack_manifest(pack_manifest)
    rail = normalize_transition_runtime_text(manifest.rail).lower()
    if rail != CAPABILITY_RAIL:
        message = 'capability pack contract requires capability rail: {}'.format(rail or '-')
        raise ValueError(message)
    merged_metadata: Dict[str, object] = {
        'source.pack_id': manifest.pack_id,
        'support.epoch': 'py36+ LTS',
        'support.claim': 'profile-driven planning plus local proof/evidence closure',
    }
    merged_metadata.update(manifest.metadata.to_dict())
    if metadata:
        merged_metadata.update(metadata)
    return CapabilityPackContract(
        contract_id=contract_id or capability_pack_contract_id(manifest.pack_id),
        pack_id=manifest.pack_id,
        rail=manifest.rail,
        subject_kinds=manifest.subject_kinds,
        contract_ids=manifest.contract_ids,
        owner_surfaces=manifest.owner_surfaces,
        entrypoint_refs=manifest.entrypoint_refs,
        effect_levels=manifest.effect_levels,
        supported_modes=manifest.supported_modes,
        required_profile_fields=manifest.required_profile_fields,
        optional_profile_fields=manifest.optional_profile_fields,
        proof_set_ids=manifest.proof_set_ids,
        evidence_sink_refs=manifest.evidence_sink_refs,
        authoring_stages=CAPABILITY_AUTHORING_STAGES,
        composition_refs=_DEFAULT_COMPOSITION_REFS,
        validation_refs=_DEFAULT_VALIDATION_REFS,
        runtime_plan_lowering_refs=capability_pack_runtime_plan_lowering_refs(manifest),
        unsupported_actions=manifest.unsupported_actions,
        downstream_boundaries=downstream_boundaries or _DEFAULT_DOWNSTREAM_BOUNDARIES,
        metadata=merged_metadata,
    )


def capability_pack_contract_id(pack_id: str) -> str:
    """Return the stable contract id for one capability pack."""
    token = normalize_transition_runtime_text(pack_id) or 'pack.default'
    return f'capability-pack-contract.{token}'


def capability_pack_contract_status(contract: CapabilityPackContract) -> str:
    """Return the current-LTS support status for a capability pack contract."""
    if 'apply' in contract.effect_levels and contract.current_lts_closure:
        return 'current-lts-local-closure'
    if contract.effect_levels:
        return 'current-lts-planning'
    return 'contract-only'


def capability_pack_runtime_plan_lowering_refs(pack_manifest: object) -> Tuple[str, ...]:
    """Return compact refs that lower one capability pack into runtime-plan space."""
    manifest = coerce_transition_pack_manifest(pack_manifest)
    refs = []
    for ref in manifest.entrypoint_refs:
        normalized = normalize_transition_runtime_text(ref)
        if not normalized:
            continue
        if 'runtime_plan' in normalized or 'runtime_plans' in normalized:
            refs.append(normalized)
    if refs:
        return tuple(refs)
    return (PROVIDER_NEUTRAL_RUNTIME_PLAN_BOUNDARY,)
