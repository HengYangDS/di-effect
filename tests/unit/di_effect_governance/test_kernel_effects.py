"""Tests for ``di_effect_governance.kernel.effects``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.governance.kernel.intents import GovernanceIntent
from di_effect_contracts.repo.governance.kernel.intents import build_governance_intent
from di_effect_contracts.repo.governance.kernel.plans import GovernancePlan
from di_effect_core.result.base import Result
from di_effect_governance.kernel.effects import GovernanceEffectEnv
from di_effect_governance.kernel.effects import plan_governance_transition

# ============================================================================
# Fakes
# ============================================================================


class SubjectResolver:
    """Fake subject resolver."""

    def resolve_subjects(self, _intent: GovernanceIntent) -> object:
        """Return one governed subject row."""
        return [
            {
                'id': 'repo.kernel',
                'owner': 'system/tao.md',
                'contract_ids': ['adr-039'],
                'proof_set_ids': ['kernel-governance'],
            }
        ]


class ReuseDecider:
    """Fake reuse decider."""

    def decide_reuse(
        self,
        _intent: GovernanceIntent,
        _subjects: object,
    ) -> Result[object, str]:
        """Return a typed reuse decision through Result."""
        return Result.success('extend')


class ProofSelector:
    """Fake proof selector."""

    def select_proofs(
        self,
        _intent: GovernanceIntent,
        _subjects: object,
        _reuse_decision: str,
    ) -> object:
        """Return an explicit proof set."""
        return ['docs-check', 'kernel-governance']


class PlanValidator:
    """Fake plan validator."""

    def validate_plan(self, plan: GovernancePlan) -> bool:
        """Accept only plans that include resolved subjects."""
        return bool(plan.subjects)


# ============================================================================
# Tests
# ============================================================================


def test_plan_governance_transition_uses_declared_reuse_decision() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        requested_verbs=['resolve', 'verify'],
        reuse_decision='extract',
    )
    env = GovernanceEffectEnv(
        subject_resolver=SubjectResolver(),
        proof_selector=ProofSelector(),
        plan_validator=PlanValidator(),
    )

    result = plan_governance_transition(intent).run(env)

    assert result.is_success()
    plan = result.unwrap()
    assert plan.transition_contract['reuse_decision'] == 'extract'
    assert plan.transition_contract['compaction_required'] is True
    assert plan.transition_contract['proof_set_ids'] == ['docs-check', 'kernel-governance']


def test_plan_governance_transition_can_inject_reuse_decider() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        requested_verbs=['resolve', 'verify'],
    )
    env = GovernanceEffectEnv(
        subject_resolver=SubjectResolver(),
        reuse_decider=ReuseDecider(),
        plan_validator=PlanValidator(),
    )

    result = plan_governance_transition(intent).run(env)

    assert result.is_success()
    plan = result.unwrap()
    assert plan.transition_contract['reuse_decision'] == 'extend'
    assert plan.transition_contract['proof_set_ids'] == ['kernel-governance']


def test_plan_governance_transition_requires_reuse_decision_or_decider() -> None:
    intent = build_governance_intent(stage='commit', subject_ids=['repo.kernel'])
    env = GovernanceEffectEnv(subject_resolver=SubjectResolver())

    result = plan_governance_transition(intent).run(env)

    assert result.is_failure()
    assert result.error.code == 'governance.reuse_decision_missing'
    assert result.error.stage == 'decide'
