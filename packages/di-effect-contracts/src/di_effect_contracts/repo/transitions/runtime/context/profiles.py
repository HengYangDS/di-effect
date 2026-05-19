"""Transition runtime profile and pack manifest contracts.

Responsibility: define the human-facing profile and pack boundary over transition runtime plans.
Usage: import from governance and capability runtimes before running or presenting transition plans.
Boundary: profile and manifest normalization only; no backend execution, proof IO, or persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import cast

from di_effect_contracts.repo.transitions.runtime.fields import DEFAULT_PLAN_MODE
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_mode,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)
from di_effect_contracts.repo.transitions.runtime.plans import TransitionPlan
from di_effect_contracts.repo.transitions.runtime.plans import build_transition_plan
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_foundation.runtime.map_backend import MapBackend
from di_effect_foundation.runtime.map_backend import map_backend

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransitionProfile:
    """Human-facing profile for one transition run context."""

    profile_id: str
    rail: str = ''
    pack_id: str = ''
    mode: str = DEFAULT_PLAN_MODE
    root_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    subject_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    proof_set_ids: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    command_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    evidence_sink_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    allowed_interventions: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize profile identity and default run mode."""
        profile_id = normalize_transition_runtime_text(self.profile_id) or 'profile.default'
        object.__setattr__(self, 'profile_id', profile_id)
        object.__setattr__(self, 'rail', normalize_transition_runtime_text(self.rail).lower())
        object.__setattr__(self, 'pack_id', normalize_transition_runtime_text(self.pack_id))
        object.__setattr__(self, 'mode', normalize_transition_runtime_mode(self.mode))
        object.__setattr__(
            self,
            'allowed_interventions',
            tuple(token.lower() for token in self.allowed_interventions),
        )

    def to_dict(self) -> dict:
        """Return a plain mapping projection for profile artifacts."""
        return {
            'profile_id': self.profile_id,
            'rail': self.rail,
            'pack_id': self.pack_id,
            'mode': self.mode,
            'root_refs': list(self.root_refs),
            'subject_refs': list(self.subject_refs),
            'proof_set_ids': list(self.proof_set_ids),
            'command_refs': list(self.command_refs),
            'evidence_sink_refs': list(self.evidence_sink_refs),
            'allowed_interventions': list(self.allowed_interventions),
            'metadata': self.metadata.to_dict(),
        }


@frozen
class TransitionPackManifest:
    """Manifest for one governance or capability transition pack."""

    pack_id: str
    rail: str = ''
    subject_kinds: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    contract_ids: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    owner_surfaces: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    entrypoint_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    default_mode: str = DEFAULT_PLAN_MODE
    supported_modes: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    unsupported_actions: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    effect_levels: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    required_profile_fields: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    optional_profile_fields: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    proof_set_ids: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    evidence_sink_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize pack identity and default run mode."""
        pack_id = normalize_transition_runtime_text(self.pack_id) or 'pack.default'
        object.__setattr__(self, 'pack_id', pack_id)
        object.__setattr__(self, 'rail', normalize_transition_runtime_text(self.rail).lower())
        object.__setattr__(
            self,
            'default_mode',
            normalize_transition_runtime_mode(self.default_mode),
        )

    def to_dict(self) -> dict:
        """Return a plain mapping projection for pack manifest artifacts."""
        return {
            'pack_id': self.pack_id,
            'rail': self.rail,
            'subject_kinds': list(self.subject_kinds),
            'contract_ids': list(self.contract_ids),
            'owner_surfaces': list(self.owner_surfaces),
            'entrypoint_refs': list(self.entrypoint_refs),
            'default_mode': self.default_mode,
            'supported_modes': list(self.supported_modes),
            'unsupported_actions': list(self.unsupported_actions),
            'effect_levels': list(self.effect_levels),
            'required_profile_fields': list(self.required_profile_fields),
            'optional_profile_fields': list(self.optional_profile_fields),
            'proof_set_ids': list(self.proof_set_ids),
            'evidence_sink_refs': list(self.evidence_sink_refs),
            'metadata': self.metadata.to_dict(),
        }


def build_transition_profile(  # noqa: PLR0913
    *,
    profile_id: str = '',
    rail: str = '',
    pack_id: str = '',
    mode: str = DEFAULT_PLAN_MODE,
    root_refs: object = None,
    subject_refs: object = None,
    proof_set_ids: object = None,
    command_refs: object = None,
    evidence_sink_refs: object = None,
    allowed_interventions: object = None,
    metadata: Mapping[str, object] | None = None,
) -> TransitionProfile:
    """Build one normalized transition profile."""
    return TransitionProfile(
        profile_id=profile_id,
        rail=rail,
        pack_id=pack_id,
        mode=mode,
        root_refs=root_refs or (),
        subject_refs=subject_refs or (),
        proof_set_ids=proof_set_ids or (),
        command_refs=command_refs or (),
        evidence_sink_refs=evidence_sink_refs or (),
        allowed_interventions=allowed_interventions or (),
        metadata=metadata or {},
    )


def build_transition_pack_manifest(  # noqa: PLR0913
    *,
    pack_id: str = '',
    rail: str = '',
    subject_kinds: object = None,
    contract_ids: object = None,
    owner_surfaces: object = None,
    entrypoint_refs: object = None,
    default_mode: str = DEFAULT_PLAN_MODE,
    supported_modes: object = None,
    unsupported_actions: object = None,
    effect_levels: object = None,
    required_profile_fields: object = None,
    optional_profile_fields: object = None,
    proof_set_ids: object = None,
    evidence_sink_refs: object = None,
    metadata: Mapping[str, object] | None = None,
) -> TransitionPackManifest:
    """Build one normalized transition pack manifest."""
    return TransitionPackManifest(
        pack_id=pack_id,
        rail=rail,
        subject_kinds=subject_kinds or (),
        contract_ids=contract_ids or (),
        owner_surfaces=owner_surfaces or (),
        entrypoint_refs=entrypoint_refs or (),
        default_mode=default_mode,
        supported_modes=supported_modes or (),
        unsupported_actions=unsupported_actions or (),
        effect_levels=effect_levels or (),
        required_profile_fields=required_profile_fields or (),
        optional_profile_fields=optional_profile_fields or (),
        proof_set_ids=proof_set_ids or (),
        evidence_sink_refs=evidence_sink_refs or (),
        metadata=metadata or {},
    )


def coerce_transition_profile(value: object) -> TransitionProfile:
    """Return one transition profile from a profile object or mapping row."""
    if isinstance(value, TransitionProfile):
        return value
    if not isinstance(value, Mapping):
        raise TypeError('transition profile must be a TransitionProfile or mapping')
    row = cast(Mapping[str, object], value)
    return build_transition_profile(
        profile_id=str(row.get('profile_id') or row.get('id') or ''),
        rail=str(row.get('rail') or ''),
        pack_id=str(row.get('pack_id') or _metadata_pack_id(row) or ''),
        mode=str(row.get('mode') or DEFAULT_PLAN_MODE),
        root_refs=row.get('root_refs'),
        subject_refs=row.get('subject_refs'),
        proof_set_ids=row.get('proof_set_ids'),
        command_refs=row.get('command_refs'),
        evidence_sink_refs=row.get('evidence_sink_refs'),
        allowed_interventions=row.get('allowed_interventions'),
        metadata=_metadata_mapping(row),
    )


def coerce_transition_pack_manifest(value: object) -> TransitionPackManifest:
    """Return one transition pack manifest from a manifest object or mapping row."""
    if isinstance(value, TransitionPackManifest):
        return value
    if not isinstance(value, Mapping):
        raise TypeError('transition pack manifest must be a TransitionPackManifest or mapping')
    row = cast(Mapping[str, object], value)
    return build_transition_pack_manifest(
        pack_id=str(row.get('pack_id') or row.get('id') or ''),
        rail=str(row.get('rail') or ''),
        subject_kinds=row.get('subject_kinds'),
        contract_ids=row.get('contract_ids'),
        owner_surfaces=row.get('owner_surfaces'),
        entrypoint_refs=row.get('entrypoint_refs'),
        default_mode=str(row.get('default_mode') or DEFAULT_PLAN_MODE),
        supported_modes=row.get('supported_modes'),
        unsupported_actions=row.get('unsupported_actions'),
        effect_levels=row.get('effect_levels'),
        required_profile_fields=row.get('required_profile_fields'),
        optional_profile_fields=row.get('optional_profile_fields'),
        proof_set_ids=row.get('proof_set_ids'),
        evidence_sink_refs=row.get('evidence_sink_refs'),
        metadata=_metadata_mapping(row),
    )


def apply_transition_runtime_context(
    plan: TransitionPlan,
    *,
    profile: object = None,
    pack_manifest: object = None,
    mode: str = '',
    metadata: Mapping[str, object] | None = None,
) -> TransitionPlan:
    """Return ``plan`` with resolved profile, pack, mode, proofs, and metadata."""
    profile_row = _optional_profile(profile)
    pack_row = _optional_pack_manifest(pack_manifest)
    selected_mode = _select_mode(plan, profile_row, pack_row, mode=mode)
    merged_metadata = _context_metadata(plan, profile_row, pack_row)
    if metadata:
        merged_metadata.update(metadata)
    return build_transition_plan(
        plan_id='' if selected_mode != plan.mode else plan.plan_id,
        transition_contract=plan.transition_contract.to_dict(),
        mode=selected_mode,
        status=plan.status,
        profile_id=_profile_id(plan, profile_row),
        pack_id=_pack_id(plan, profile_row, pack_row),
        artifacts=plan.artifacts,
        proof_set_ids=_merge_tokens(
            plan.proof_set_ids,
            profile_row.proof_set_ids if profile_row else (),
            pack_row.proof_set_ids if pack_row else (),
        ),
        metadata=merged_metadata,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _optional_profile(value: object) -> TransitionProfile | None:
    if value in (None, ''):
        return None
    return coerce_transition_profile(value)


def _optional_pack_manifest(value: object) -> TransitionPackManifest | None:
    if value in (None, ''):
        return None
    return coerce_transition_pack_manifest(value)


def _select_mode(
    plan: TransitionPlan,
    profile: TransitionProfile | None,
    pack_manifest: TransitionPackManifest | None,
    *,
    mode: str,
) -> str:
    if normalize_transition_runtime_text(mode):
        return normalize_transition_runtime_mode(mode)
    if profile is not None:
        return profile.mode
    if pack_manifest is not None:
        return pack_manifest.default_mode
    return plan.mode


def _profile_id(plan: TransitionPlan, profile: TransitionProfile | None) -> str:
    if profile is not None:
        return profile.profile_id
    return plan.profile_id


def _pack_id(
    plan: TransitionPlan,
    profile: TransitionProfile | None,
    pack_manifest: TransitionPackManifest | None,
) -> str:
    if pack_manifest is not None:
        return pack_manifest.pack_id
    if profile is not None and profile.pack_id:
        return profile.pack_id
    return plan.pack_id


def _context_metadata(
    plan: TransitionPlan,
    profile: TransitionProfile | None,
    pack_manifest: TransitionPackManifest | None,
) -> dict:
    payload = plan.metadata.to_dict()
    if profile is not None:
        payload.update(
            {
                'profile.id': profile.profile_id,
                'profile.rail': profile.rail,
                'profile.pack_id': profile.pack_id,
                'profile.root_refs': profile.root_refs,
                'profile.subject_refs': profile.subject_refs,
                'profile.command_refs': profile.command_refs,
                'profile.evidence_sink_refs': profile.evidence_sink_refs,
                'profile.allowed_interventions': profile.allowed_interventions,
            }
        )
    if pack_manifest is not None:
        payload.update(
            {
                'pack.id': pack_manifest.pack_id,
                'pack.rail': pack_manifest.rail,
                'pack.subject_kinds': pack_manifest.subject_kinds,
                'pack.contract_ids': pack_manifest.contract_ids,
                'pack.owner_surfaces': pack_manifest.owner_surfaces,
                'pack.entrypoint_refs': pack_manifest.entrypoint_refs,
                'pack.effect_levels': pack_manifest.effect_levels,
                'pack.evidence_sink_refs': pack_manifest.evidence_sink_refs,
            }
        )
    return payload


def _merge_tokens(*rows: object) -> tuple[str, ...]:
    values = []
    seen = set()
    for row in rows:
        for token in normalize_transition_runtime_tokens(row):
            if token in seen:
                continue
            seen.add(token)
            values.append(token)
    return tuple(values)


def _metadata_mapping(value: Mapping[str, object]) -> Mapping[str, object]:
    metadata = value.get('metadata')
    if isinstance(metadata, Mapping):
        return cast(Mapping[str, object], metadata)
    return {}


def _metadata_pack_id(value: Mapping[str, object]) -> str:
    metadata = _metadata_mapping(value)
    return (
        normalize_transition_runtime_text(metadata.get('pack.id'))
        or normalize_transition_runtime_text(metadata.get('pack_id'))
        or normalize_transition_runtime_text(metadata.get('pack'))
    )
