"""Policy engine implementation.

Responsibility: Evaluate policy rules in order so behavior stays consistent.
Usage: Register rules and call evaluate.
Boundary: No IO or persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.rule import PolicyRule
from di_effect_core.policy.strategies import StrategyRegistry

# ============================================================================
# Public API
# ============================================================================


class PolicyEngine:
    """Rule engine for policy evaluation."""

    __slots__ = ("_rules",)

    def __init__(self, rules: Iterable[PolicyRule] | None = None) -> None:
        """Initialize the policy engine."""
        self._rules: StrategyRegistry[PolicyRule] = StrategyRegistry()
        if rules is not None:
            for rule in rules:
                self.register(rule)

    def register(self, rule: PolicyRule, *, priority: int = 0) -> None:
        """Register a policy rule with optional priority."""
        self._rules.register(rule, priority=priority)

    def unregister(self, rule: PolicyRule) -> None:
        """Remove a policy rule by identity."""
        self._rules.unregister(rule)

    def clear(self) -> None:
        """Remove all policy rules."""
        self._rules.clear()

    def snapshot(self) -> tuple[PolicyRule, ...]:
        """Return a stable snapshot of policy rules in execution order."""
        return tuple(self._rules.snapshot())

    def evaluate(self, context: PolicyContext) -> tuple[ValidationIssue, ...]:
        """Evaluate all rules for the given context."""
        issues = []
        for rule in self._rules:
            issues.extend(rule.evaluate(context))
        return tuple(issues)
