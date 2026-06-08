"""Orchestration projection-bundle transition runtime plan bridge.

Responsibility: lower provider projection bundles into provider-neutral transition runtime plans.
Usage: import after ``build_projection_bundle`` creates adapter projections from a compiled source.
Boundary: projection-plan lowering only; no provider execution, proof execution, evidence IO, or
persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import cast

from di_effect_contracts.repo.transitions.contract.build import build_transition_contract
from di_effect_contracts.repo.transitions.runtime.artifacts import TransitionArtifact
from di_effect_contracts.repo.transitions.runtime.artifacts import build_transition_artifact
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionPackManifest
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionProfile
from di_effect_contracts.repo.transitions.runtime.context.profiles import (
    apply_transition_runtime_context,
)
from di_effect_contracts.repo.transitions.runtime.context.profiles import (
    build_transition_pack_manifest,
)
from di_effect_contracts.repo.transitions.runtime.plans import TransitionPlan
from di_effect_contracts.repo.transitions.runtime.plans import build_transition_plan
from di_effect_orchestration.runtime.projection_bundle import OrchestrationProjectionBundle

# ============================================================================
# Types and Constants
# ============================================================================

_PROJECTION_CONTRACT_ID = 'orchestration-projection-bundle'
_PROJECTION_OWNER_SURFACE = (
    'packages/di-effect-orchestration/src/di_effect_orchestration/runtime/projection_bundle.py'
)
_SUPPORTED_GATE_MODES = ('observe', 'advise')
_SUPPORTED_EFFECT_LEVELS = ('dry-run', 'advise', 'apply')
_UNSUPPORTED_GATE_ACTIONS = (
    'block',
    'auto',
    'mutation',
    'rollback',
    'provider_execution',
    'provider_persistence',
)
_REQUIRED_PROFILE_FIELDS = ('profile_id', 'rail', 'pack_id', 'subject_refs')
_OPTIONAL_PROFILE_FIELDS = (
    'root_refs',
    'proof_set_ids',
    'command_refs',
    'evidence_sink_refs',
    'allowed_interventions',
)

# ============================================================================
# Definition Bindings
# ============================================================================

_DEFAULT_PROJECTION_PACK_ID = 'orchestration-projection'
_DEFAULT_PROJECTION_MODE = 'observe'

# ============================================================================
# Public API
# ============================================================================


def build_projection_bundle_runtime_plan(
    bundle: OrchestrationProjectionBundle,
    *,
    mode: str = '',
    profile_id: str = '',
    pack_id: str = _DEFAULT_PROJECTION_PACK_ID,
    profile: TransitionProfile | None = None,
    pack_manifest: TransitionPackManifest | None = None,
    proof_set_ids: object = None,
    metadata: Mapping[str, object] | None = None,
) -> TransitionPlan:
    """Lower one projection bundle into a transition runtime plan."""
    subject_ref = build_projection_bundle_subject_ref(bundle)
    artifacts = projection_bundle_transition_artifacts(bundle)
    transition_contract = build_transition_contract(
        stage='project',
        subject_ids=[subject_ref],
        contract_ids=[_PROJECTION_CONTRACT_ID],
        owner_surfaces=[_PROJECTION_OWNER_SURFACE],
        proof_set_ids=proof_set_ids or (),
        reuse_decision='reuse',
        reuse_decision_source='capability-pack',
        verbs=['project', 'verify'],
        inscription_refs=[ref for artifact in artifacts for ref in artifact.source_refs],
    )
    merged_metadata: dict[str, object] = {
        'orchestration.name': bundle.source.plan.name,
        'orchestration.projections': tuple(sorted(bundle.projections.keys())),
    }
    if metadata:
        merged_metadata.update(metadata)
    runtime_plan = build_transition_plan(
        transition_contract=transition_contract,
        mode=mode or _DEFAULT_PROJECTION_MODE,
        profile_id=profile_id,
        pack_id=pack_id,
        artifacts=artifacts,
        proof_set_ids=proof_set_ids or (),
        metadata=merged_metadata,
    )
    return apply_transition_runtime_context(
        runtime_plan,
        profile=profile,
        pack_manifest=pack_manifest,
        mode=mode,
    )


def build_projection_bundle_subject_ref(bundle: OrchestrationProjectionBundle) -> str:
    """Return the governed subject ref for one orchestration projection bundle."""
    return 'orchestration-projection.{}'.format(
        str(bundle.source.plan.name or '').strip() or 'unnamed'
    )


def projection_bundle_transition_artifacts(
    bundle: OrchestrationProjectionBundle,
) -> tuple[TransitionArtifact, ...]:
    """Return transition artifacts from one orchestration projection bundle."""
    ir_artifacts = bundle.source.plan.ir or {}
    pipeline_cas = _mapping_value(ir_artifacts, 'cas')
    if not pipeline_cas:
        return ()
    source_ref = str(pipeline_cas.get('path') or '').strip()
    return (
        build_transition_artifact(
            kind='orchestration-projection-bundle',
            subject_refs=[build_projection_bundle_subject_ref(bundle)],
            source_refs=[source_ref] if source_ref else (),
            normalized_hash=str(pipeline_cas.get('hash') or '').strip(),
            compiler_id='di_effect_orchestration.runtime.projections.runtime_plans',
            projection_refs=tuple(sorted(bundle.projections.keys())),
        ),
    )


def build_projection_bundle_pack_manifest(
    *,
    pack_id: str = _DEFAULT_PROJECTION_PACK_ID,
    default_mode: str = _DEFAULT_PROJECTION_MODE,
    proof_set_ids: object = None,
    evidence_sink_refs: object = None,
    metadata: Mapping[str, object] | None = None,
) -> TransitionPackManifest:
    """Build the current LTS orchestration projection capability pack manifest."""
    merged_metadata: dict[str, object] = {
        'capability.kind': 'orchestration-projection',
        'runtime.scope': 'projection',
        'runtime.apply_closures': ('local-filesystem',),
    }
    if metadata:
        merged_metadata.update(metadata)
    return build_transition_pack_manifest(
        pack_id=pack_id,
        rail='capability',
        subject_kinds=['orchestration-projection'],
        contract_ids=[_PROJECTION_CONTRACT_ID],
        owner_surfaces=[_PROJECTION_OWNER_SURFACE],
        entrypoint_refs=[
            'di_effect_orchestration.runtime.projection_bundle.build_projection_bundle',
            'di_effect_orchestration.runtime.projections.runtime_plans.'
            'build_projection_bundle_runtime_plan',
        ],
        default_mode=default_mode,
        supported_modes=_SUPPORTED_GATE_MODES,
        unsupported_actions=_UNSUPPORTED_GATE_ACTIONS,
        effect_levels=_SUPPORTED_EFFECT_LEVELS,
        required_profile_fields=_REQUIRED_PROFILE_FIELDS,
        optional_profile_fields=_OPTIONAL_PROFILE_FIELDS,
        proof_set_ids=proof_set_ids or (),
        evidence_sink_refs=evidence_sink_refs or (),
        metadata=merged_metadata,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _mapping_value(source: object, key: str) -> Mapping[str, object]:
    if not isinstance(source, Mapping):
        return {}
    mapping = cast('Mapping[str, object]', source)
    value = mapping.get(key)
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}
