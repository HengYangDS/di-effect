"""Governance transition runtime plan bridge.

Responsibility: lower governance planning-kernel contracts into provider-neutral transition runtime
plans.
Usage: import from governance runtime adapters after ``plan_governance_transition`` succeeds.
Boundary: plan lowering only; no scanning, mutation, proof execution, persistence, or projection.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_contracts.repo.governance.kernel.plans import GovernancePlan
from di_effect_contracts.repo.transitions.runtime.plans import TransitionPlan
from di_effect_contracts.repo.transitions.runtime.plans import build_transition_plan

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_GOVERNANCE_PACK_ID = 'governance'
_DEFAULT_GOVERNANCE_MODE = 'observe'

# ============================================================================
# Public API
# ============================================================================


def build_governance_runtime_plan(
    plan: GovernancePlan,
    *,
    mode: str = _DEFAULT_GOVERNANCE_MODE,
    profile_id: str = '',
    pack_id: str = _DEFAULT_GOVERNANCE_PACK_ID,
    artifacts: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> TransitionPlan:
    """Lower one governance plan into a provider-neutral transition runtime plan."""
    merged_metadata = {
        'governance_intent_id': plan.intent.intent_id,
        'governance_stage': plan.intent.stage,
    }
    merged_metadata.update(plan.metadata.to_dict())
    if metadata:
        merged_metadata.update(metadata)
    return build_transition_plan(
        transition_contract=plan.transition_contract.to_dict(),
        mode=mode,
        profile_id=profile_id,
        pack_id=pack_id,
        artifacts=artifacts or (),
        proof_set_ids=plan.proof_set_ids,
        metadata=merged_metadata,
    )
