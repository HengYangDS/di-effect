"""Tests for ``di_effect_governance.kernel.effects``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.governance.kernel.intents import GovernanceIntent
from di_effect_contracts.repo.governance.kernel.intents import build_governance_intent
from di_effect_contracts.repo.governance.kernel.plans import GovernancePlan
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.result.base import Result
from di_effect_core.runtime.clock.frozen import FrozenClock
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


class RecordingEventBus:
    """Fake event bus that records accepted envelopes."""

    def __init__(self) -> None:
        """Initialize an empty event list."""
        self.events: list[EventEnvelope] = []

    def publish(self, event: EventEnvelope) -> Result[Exception, EventEnvelope]:
        """Record an event envelope."""
        self.events.append(event)
        return Result.success(event)


class FailingEventBus:
    """Fake event bus that rejects publication."""

    def publish(self, event: EventEnvelope) -> Result[Exception, EventEnvelope]:
        """Reject an event envelope."""
        _ = event
        return Result.failure(RuntimeError('event sink unavailable'))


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


def test_plan_governance_transition_publishes_stage_events_with_injected_clock() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        requested_verbs=['resolve', 'verify'],
        reuse_decision='extract',
    )
    event_bus = RecordingEventBus()
    env = GovernanceEffectEnv(
        subject_resolver=SubjectResolver(),
        proof_selector=ProofSelector(),
        plan_validator=PlanValidator(),
        event_bus=event_bus,
        clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0),
    )

    result = plan_governance_transition(intent).run(env)

    assert result.is_success()
    assert [event.name for event in event_bus.events] == [
        'governance.subjects.resolved',
        'governance.reuse.decided',
        'governance.proofs.selected',
        'governance.plan.built',
        'governance.plan.validated',
    ]
    assert {event.timestamp for event in event_bus.events} == {1_700_000_000.5}
    assert [event.context['governance.event_stage'] for event in event_bus.events] == [
        'resolve',
        'decide',
        'prove',
        'plan',
        'verify',
    ]
    assert event_bus.events[0].payload == {
        'subject_ids': ('repo.kernel',),
        'subject_count': 1,
    }
    assert event_bus.events[1].payload['reuse_decision'] == 'extract'
    assert event_bus.events[2].payload['proof_set_ids'] == ('docs-check', 'kernel-governance')
    assert event_bus.events[-1].payload['transition_stage'] == 'commit'


def test_plan_governance_transition_returns_failure_when_event_bus_rejects_event() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        reuse_decision='extend',
    )
    env = GovernanceEffectEnv(
        subject_resolver=SubjectResolver(),
        event_bus=FailingEventBus(),
        clock=FrozenClock(wall_time=1.0),
    )

    result = plan_governance_transition(intent).run(env)
    error = result.fold(lambda failure: failure, lambda _plan: None)

    assert result.is_failure()
    assert error is not None
    assert error.code == 'governance.event_publish_failed'
    assert error.stage == 'resolve'
    assert error.details.to_dict()['event_name'] == 'governance.subjects.resolved'


def test_plan_governance_transition_requires_reuse_decision_or_decider() -> None:
    intent = build_governance_intent(stage='commit', subject_ids=['repo.kernel'])
    env = GovernanceEffectEnv(subject_resolver=SubjectResolver())

    result = plan_governance_transition(intent).run(env)
    error = result.fold(lambda failure: failure, lambda _plan: None)

    assert result.is_failure()
    assert error is not None
    assert error.code == 'governance.reuse_decision_missing'
    assert error.stage == 'decide'
