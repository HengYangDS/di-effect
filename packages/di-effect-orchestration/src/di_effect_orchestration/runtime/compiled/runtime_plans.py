"""Compiled orchestration transition runtime plan bridge.

Responsibility: lower compiled orchestration sources into provider-neutral transition runtime
plans.
Usage: import from capability pack runtimes after ``compile_orchestration_source`` succeeds.
Boundary: plan lowering only; no provider export, durable execution, proof execution, or IO.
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
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource

# ============================================================================
# Types and Constants
# ============================================================================

_ORCHESTRATION_CONTRACT_ID = 'compiled-orchestration-source'
_ORCHESTRATION_OWNER_SURFACE = (
    'packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compilation.py'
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

_DEFAULT_ORCHESTRATION_PACK_ID = 'orchestration-compiled-source'
_DEFAULT_ORCHESTRATION_MODE = 'observe'

# ============================================================================
# Public API
# ============================================================================


def build_orchestration_runtime_plan(
    source: CompiledOrchestrationSource,
    *,
    mode: str = '',
    profile_id: str = '',
    pack_id: str = _DEFAULT_ORCHESTRATION_PACK_ID,
    profile: TransitionProfile | None = None,
    pack_manifest: TransitionPackManifest | None = None,
    proof_set_ids: object = None,
    metadata: Mapping[str, object] | None = None,
) -> TransitionPlan:
    """Lower one compiled orchestration source into a transition runtime plan."""
    subject_ref = build_orchestration_subject_ref(source)
    artifacts = orchestration_transition_artifacts(source)
    transition_contract = build_transition_contract(
        stage='compile',
        subject_ids=[subject_ref],
        contract_ids=[_ORCHESTRATION_CONTRACT_ID],
        owner_surfaces=[_ORCHESTRATION_OWNER_SURFACE],
        proof_set_ids=proof_set_ids or (),
        reuse_decision='reuse',
        reuse_decision_source='capability-pack',
        verbs=['construct', 'verify'],
        inscription_refs=[ref for artifact in artifacts for ref in artifact.source_refs],
    )
    merged_metadata: dict[str, object] = {
        'orchestration.name': source.plan.name,
        'orchestration.order': source.plan.order,
        'orchestration.edges': source.plan.edges,
        'orchestration.roots': source.plan.roots,
    }
    if metadata:
        merged_metadata.update(metadata)
    runtime_plan = build_transition_plan(
        transition_contract=transition_contract,
        mode=mode or _DEFAULT_ORCHESTRATION_MODE,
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


def build_orchestration_subject_ref(source: CompiledOrchestrationSource) -> str:
    """Return the governed subject ref for one compiled orchestration source."""
    return 'orchestration.{}'.format(str(source.plan.name or '').strip() or 'unnamed')


def orchestration_transition_artifacts(
    source: CompiledOrchestrationSource,
) -> tuple[TransitionArtifact, ...]:
    """Return transition artifacts from the compiled orchestration IR payload."""
    ir_artifacts = source.plan.ir or {}
    subject_ref = build_orchestration_subject_ref(source)
    pipeline_cas = _mapping_value(ir_artifacts, 'cas')
    if not pipeline_cas:
        return ()
    return (
        _artifact_from_cas(
            kind='compiled-orchestration-source',
            subject_ref=subject_ref,
            cas=pipeline_cas,
        ),
    )


def build_orchestration_pack_manifest(
    *,
    pack_id: str = _DEFAULT_ORCHESTRATION_PACK_ID,
    default_mode: str = _DEFAULT_ORCHESTRATION_MODE,
    proof_set_ids: object = None,
    evidence_sink_refs: object = None,
    metadata: Mapping[str, object] | None = None,
) -> TransitionPackManifest:
    """Build the current LTS compiled orchestration capability pack manifest."""
    merged_metadata: dict[str, object] = {
        'capability.kind': 'orchestration',
        'runtime.scope': 'compile',
        'runtime.apply_closures': ('local-filesystem',),
    }
    if metadata:
        merged_metadata.update(metadata)
    return build_transition_pack_manifest(
        pack_id=pack_id,
        rail='capability',
        subject_kinds=['orchestration'],
        contract_ids=[_ORCHESTRATION_CONTRACT_ID],
        owner_surfaces=[_ORCHESTRATION_OWNER_SURFACE],
        entrypoint_refs=[
            'di_effect_orchestration.runtime.compilation.compile_orchestration_source',
            'di_effect_orchestration.runtime.compiled.runtime_plans.'
            'build_orchestration_runtime_plan',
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


def _artifact_from_cas(
    *,
    kind: str,
    subject_ref: str,
    cas: Mapping[str, object],
) -> TransitionArtifact:
    source_ref = str(cas.get('path') or '').strip()
    return build_transition_artifact(
        kind=kind,
        subject_refs=[subject_ref],
        source_refs=[source_ref] if source_ref else (),
        normalized_hash=str(cas.get('hash') or '').strip(),
        compiler_id='di_effect_orchestration.runtime.compiled.runtime_plans',
    )


def _mapping_value(source: object, key: str) -> Mapping[str, object]:
    if not isinstance(source, Mapping):
        return {}
    mapping = cast('Mapping[str, object]', source)
    value = mapping.get(key)
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}
