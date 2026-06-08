"""Tests for governance policy effect programs."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field

from di_effect_core.diagnostics.validation import issue
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.rule import PolicyRule
from di_effect_core.result.base import Result
from di_effect_core.runtime.clock.frozen import FrozenClock
from di_effect_tooling.repo.policy.runtime.effect_substrate.environment import GovernanceRuntimeEnv
from di_effect_tooling.repo.policy.runtime.effect_substrate.program import (
    build_governance_policy_program,
)

# ============================================================================
# Private Helpers
# ============================================================================


@dataclass
class _RecordingEventBus:
    events: list[EventEnvelope] = field(default_factory=list)

    def publish(self, event: EventEnvelope) -> Result[Exception, EventEnvelope]:
        self.events.append(event)
        return Result.success(event)


@dataclass
class _RecordingEvidenceSink:
    payloads: list[Mapping[str, object]] = field(default_factory=list)

    def record(self, payload: Mapping[str, object]) -> Result[Exception, Mapping[str, object]]:
        self.payloads.append(payload)
        return Result.success(payload)


@dataclass(frozen=True)
class _FailingEventBus:
    error: Exception

    def publish(self, event: EventEnvelope) -> Result[Exception, EventEnvelope]:
        _ = event
        return Result.failure(self.error)


@dataclass(frozen=True)
class _FailingEvidenceSink:
    error: Exception

    def record(self, payload: Mapping[str, object]) -> Result[Exception, Mapping[str, object]]:
        _ = payload
        return Result.failure(self.error)


# ============================================================================
# Tests
# ============================================================================


def test_governance_policy_program_publishes_event_and_evidence() -> None:
    event_bus = _RecordingEventBus()
    evidence_sink = _RecordingEvidenceSink()
    env = GovernanceRuntimeEnv(
        clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0),
        event_bus=event_bus,
        evidence_sink=evidence_sink,
    )
    context = PolicyContext(data={'ok': False}, scope='repo', strict=True, meta={'phase': 'C'})
    rule = PolicyRule(
        name='repo-rule',
        handler=lambda ctx: [issue('not ok')] if ctx.get('ok') is False else [],
    )

    result = build_governance_policy_program(context=context, rules=(rule,)).run(env)

    assert result.is_success()
    run = result.unwrap()
    assert [item.message for item in run.issues] == ['not ok']
    assert event_bus.events[0].name == 'di-effect.governance.policy.evaluated'
    assert event_bus.events[0].timestamp == 1_700_000_000.5
    assert evidence_sink.payloads[0]['issue_count'] == 1
    assert evidence_sink.payloads[0]['generated_at'] == '2023-11-14T22:13:20.500000+00:00'
    assert run.to_dict()['context'] == {'scope': 'repo', 'strict': True, 'meta': {'phase': 'C'}}


def test_governance_policy_program_returns_event_bus_failure() -> None:
    env = GovernanceRuntimeEnv(
        clock=FrozenClock(wall_time=1.0, monotonic_time=1.0),
        event_bus=_FailingEventBus(RuntimeError('event failed')),
        evidence_sink=_RecordingEvidenceSink(),
    )

    result = build_governance_policy_program(
        context=PolicyContext(data={}),
        rules=(),
    ).run(env)

    assert result.is_failure()
    assert str(result.fold(lambda error: error, lambda _run: None)) == 'event failed'


def test_governance_policy_program_returns_evidence_sink_failure() -> None:
    env = GovernanceRuntimeEnv(
        clock=FrozenClock(wall_time=1.0, monotonic_time=1.0),
        event_bus=_RecordingEventBus(),
        evidence_sink=_FailingEvidenceSink(RuntimeError('evidence failed')),
    )

    result = build_governance_policy_program(
        context=PolicyContext(data={}),
        rules=(),
    ).run(env)

    assert result.is_failure()
    assert str(result.fold(lambda error: error, lambda _run: None)) == 'evidence failed'
