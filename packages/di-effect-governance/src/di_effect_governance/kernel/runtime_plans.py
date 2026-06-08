"""Governance transition runtime plan bridge.

Responsibility: lower governance planning-kernel contracts into provider-neutral transition runtime
plans.
Usage: import from governance runtime adapters after ``plan_governance_transition`` succeeds.
Boundary: plan lowering only; no scanning, mutation, proof execution, persistence, or projection.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_contracts.repo.governance.kernel.plans import GovernancePlan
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

# ============================================================================
# Types and Constants
# ============================================================================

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
_GOVERNANCE_OWNER_SURFACE = (
    'packages/di-effect-governance/src/di_effect_governance/kernel/effects.py'
)
_GOVERNANCE_RUNTIME_OWNER_SURFACE = (
    'packages/di-effect-governance/src/di_effect_governance/kernel/runtime.py'
)

# ============================================================================
# Definition Bindings
# ============================================================================

_DEFAULT_GOVERNANCE_PACK_ID = 'governance'
_DEFAULT_GOVERNANCE_MODE = 'observe'

# ============================================================================
# Public API
# ============================================================================


def build_governance_runtime_plan(
    plan: GovernancePlan,
    *,
    mode: str = '',
    profile_id: str = '',
    pack_id: str = _DEFAULT_GOVERNANCE_PACK_ID,
    profile: TransitionProfile | None = None,
    pack_manifest: TransitionPackManifest | None = None,
    artifacts: object = None,
    metadata: Mapping[str, object] | None = None,
) -> TransitionPlan:
    """Lower one governance plan into a provider-neutral transition runtime plan."""
    merged_metadata: dict[str, object] = {
        'governance_intent_id': plan.intent.intent_id,
        'governance_stage': plan.intent.stage,
    }
    merged_metadata.update(plan.metadata.to_dict())
    if metadata:
        merged_metadata.update(metadata)
    runtime_plan = build_transition_plan(
        transition_contract=plan.transition_contract.to_dict(),
        mode=mode or _DEFAULT_GOVERNANCE_MODE,
        profile_id=profile_id,
        pack_id=pack_id,
        artifacts=artifacts or (),
        proof_set_ids=plan.proof_set_ids,
        metadata=merged_metadata,
    )
    return apply_transition_runtime_context(
        runtime_plan,
        profile=profile,
        pack_manifest=pack_manifest,
        mode=mode,
    )


def build_governance_pack_manifest(
    *,
    pack_id: str = _DEFAULT_GOVERNANCE_PACK_ID,
    default_mode: str = _DEFAULT_GOVERNANCE_MODE,
    proof_set_ids: object = None,
    metadata: Mapping[str, object] | None = None,
) -> TransitionPackManifest:
    """Build the current LTS governance transition pack manifest."""
    merged_metadata: dict[str, object] = {
        'runtime.scope': 'planning',
        'runtime.apply_closures': ('local-filesystem',),
        'runtime.mutation_modes': (),
    }
    if metadata:
        merged_metadata.update(metadata)
    return build_transition_pack_manifest(
        pack_id=pack_id,
        rail='governance',
        subject_kinds=['governance-subject', 'repo-subject', 'project-subject'],
        owner_surfaces=[_GOVERNANCE_OWNER_SURFACE, _GOVERNANCE_RUNTIME_OWNER_SURFACE],
        entrypoint_refs=[
            'di_effect_governance.kernel.effects.plan_governance_transition',
            'di_effect_governance.kernel.runtime_plans.build_governance_runtime_plan',
        ],
        default_mode=default_mode,
        supported_modes=_SUPPORTED_GATE_MODES,
        unsupported_actions=_UNSUPPORTED_GATE_ACTIONS,
        effect_levels=_SUPPORTED_EFFECT_LEVELS,
        required_profile_fields=_REQUIRED_PROFILE_FIELDS,
        optional_profile_fields=_OPTIONAL_PROFILE_FIELDS,
        proof_set_ids=proof_set_ids or (),
        metadata=merged_metadata,
    )
