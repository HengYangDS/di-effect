"""Tests for governance transition runtime plan lowering."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.governance.kernel.intents import build_governance_intent
from di_effect_contracts.repo.governance.kernel.plans import build_governance_plan
from di_effect_contracts.repo.governance.kernel.subjects import build_governance_subject
from di_effect_contracts.repo.transitions.runtime.context.profiles import build_transition_profile
from di_effect_governance.kernel.effects import GovernanceEffectEnv
from di_effect_governance.kernel.runtime import GovernanceTransitionRuntime
from di_effect_governance.kernel.runtime_plans import build_governance_pack_manifest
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


def test_build_governance_runtime_plan_applies_profile_and_pack_manifest() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        reuse_decision='extend',
    )
    subject = build_governance_subject(
        subject_id='repo.kernel',
        owner_surface='system/tao.md',
        proof_set_ids=['kernel-governance'],
    )
    governance_plan = build_governance_plan(intent, [subject])
    profile = build_transition_profile(
        profile_id='repo.local',
        rail='governance',
        mode='advise',
        proof_set_ids=['profile-proof'],
    )
    pack = build_governance_pack_manifest(proof_set_ids=['pack-proof'])

    runtime_plan = build_governance_runtime_plan(
        governance_plan,
        profile=profile,
        pack_manifest=pack,
    )

    assert runtime_plan.mode == 'advise'
    assert runtime_plan.profile_id == 'repo.local'
    assert runtime_plan.pack_id == 'governance'
    assert runtime_plan.proof_set_ids == (
        'kernel-governance',
        'profile-proof',
        'pack-proof',
    )
    assert runtime_plan.metadata.to_dict()['pack.rail'] == 'governance'


def test_governance_transition_runtime_builds_observe_advise_outcome() -> None:
    subject = build_governance_subject(
        subject_id='repo.kernel',
        owner_surface='system/tao.md',
        proof_set_ids=['kernel-governance'],
    )
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        reuse_decision='extend',
    )
    runtime = GovernanceTransitionRuntime(
        GovernanceEffectEnv(subject_resolver=lambda _intent: [subject]),
        replay_commands=['./di-effect repo check layout module-layout --changed-only'],
    )

    result = runtime.run_intent(intent, mode='advise')

    assert result.is_success()
    outcome = result.unwrap()
    assert outcome.run.plan.mode == 'advise'
    assert outcome.run.plan.pack_id == 'governance'
    assert outcome.evidence_bundle.proof_set_ids == ('kernel-governance',)
    assert outcome.evidence_bundle.replay_commands == (
        './di-effect repo check layout module-layout --changed-only',
    )
    assert outcome.chronicle_event.to_dict()['event'] == 'governance.transition.advised'
    assert outcome.notes == 'planning runtime completed without mutation or proof execution'


def test_governance_transition_runtime_rejects_mutation_modes_for_now() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        reuse_decision='extend',
    )
    runtime = GovernanceTransitionRuntime(GovernanceEffectEnv(subject_resolver=lambda _intent: []))

    result = runtime.run_intent(intent, mode='block')

    assert result.is_failure()
    assert result.error.code == 'governance.runtime_mode_unsupported'
