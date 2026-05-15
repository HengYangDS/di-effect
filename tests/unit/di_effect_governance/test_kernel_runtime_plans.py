"""Tests for governance transition runtime plan lowering."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.governance.kernel.intents import build_governance_intent
from di_effect_contracts.repo.governance.kernel.plans import build_governance_plan
from di_effect_contracts.repo.governance.kernel.subjects import build_governance_subject
from di_effect_governance.kernel.runtime_plans import build_governance_runtime_plan

# ============================================================================
# Tests
# ============================================================================


def test_build_governance_runtime_plan_preserves_transition_contract_and_proofs() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        requested_verbs=['resolve', 'verify'],
        reuse_decision='extend',
    )
    subject = build_governance_subject(
        subject_id='repo.kernel',
        owner_surface='system/tao.md',
        proof_set_ids=['kernel-governance'],
    )
    governance_plan = build_governance_plan(
        intent,
        [subject],
        proof_set_ids=['docs-check'],
        metadata={'source': 'unit'},
    )

    runtime_plan = build_governance_runtime_plan(
        governance_plan,
        mode='advise',
        profile_id='repo.local',
        metadata={'operator': 'codex'},
    )

    assert runtime_plan.plan_id == 'plan.transition.commit.repo.kernel.advise'
    assert runtime_plan.mode == 'advise'
    assert runtime_plan.profile_id == 'repo.local'
    assert runtime_plan.pack_id == 'governance'
    assert runtime_plan.proof_set_ids == ('docs-check', 'kernel-governance')
    assert runtime_plan.transition_contract.to_dict()['reuse_decision'] == 'extend'
    assert runtime_plan.metadata.to_dict() == {
        'governance_intent_id': 'governance.intent.commit.repo.kernel',
        'governance_stage': 'commit',
        'operator': 'codex',
        'source': 'unit',
    }
