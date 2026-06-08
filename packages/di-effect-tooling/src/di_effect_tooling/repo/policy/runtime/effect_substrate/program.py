"""Governance policy effect programs.

Responsibility: Run policy evaluation through core Effect while publishing event and evidence facts.
Usage: Import from governance checks that need an injected clock, event bus, and evidence sink.
Boundary: No command parsing, filesystem IO, backend activation, or policy rule ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from dataclasses import dataclass

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.events.envelope import build_event
from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.policy.rule import PolicyRule
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_tooling.repo.policy.runtime.effect_substrate.environment import GovernanceRuntimeEnv

# ============================================================================
# Public API
# ============================================================================


@dataclass(frozen=True)
class GovernancePolicyRun:
    """Result of one governance policy effect program."""

    context: PolicyContext
    issues: tuple[ValidationIssue, ...]
    event: EventEnvelope
    evidence: Mapping[str, object]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly run projection."""
        return {
            'context': {
                'scope': self.context.scope,
                'strict': self.context.strict,
                'meta': dict(self.context.meta),
            },
            'issues': [issue.to_dict() for issue in self.issues],
            'event': self.event.to_dict(),
            'evidence': dict(self.evidence),
        }


def build_governance_policy_program(
    *,
    context: PolicyContext,
    rules: tuple[PolicyRule, ...],
    event_name: str = 'di-effect.governance.policy.evaluated',
    evidence_ref: str = 'governance-policy-run',
) -> Effect[GovernanceRuntimeEnv, Exception, GovernancePolicyRun]:
    """Build a governance policy effect program."""

    def _run(env: GovernanceRuntimeEnv) -> Result[Exception, GovernancePolicyRun]:
        issues = PolicyEngine(rules).evaluate(context)
        event = build_event(
            event_name,
            payload={
                'scope': context.scope,
                'strict': context.strict,
                'issue_count': len(issues),
                'evidence_ref': evidence_ref,
            },
            context=context.meta,
            tags=('governance', 'policy'),
            timestamp=env.clock.timestamp(),
        )
        published = env.event_bus.publish(event)
        if published.is_failure():
            return Result.failure(published.fold(lambda error: error, lambda _event: None))
        evidence_payload = _build_evidence_payload(
            context=context,
            issues=issues,
            event=event,
            evidence_ref=evidence_ref,
            generated_at=env.clock.utc_now().isoformat(),
        )
        recorded = env.evidence_sink.record(evidence_payload)
        if recorded.is_failure():
            return Result.failure(recorded.fold(lambda error: error, lambda _payload: None))
        return Result.success(
            GovernancePolicyRun(
                context=context,
                issues=issues,
                event=published.unwrap(),
                evidence=recorded.unwrap(),
            )
        )

    return Effect(_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_evidence_payload(
    *,
    context: PolicyContext,
    issues: tuple[ValidationIssue, ...],
    event: EventEnvelope,
    evidence_ref: str,
    generated_at: str,
) -> dict[str, object]:
    return {
        'schema_version': 'di-effect.governance-policy-evidence.v1',
        'evidence_ref': evidence_ref,
        'generated_at': generated_at,
        'scope': context.scope,
        'strict': context.strict,
        'issue_count': len(issues),
        'issues': [issue.to_dict() for issue in issues],
        'event': event.to_dict(),
    }
