"""Policy engine implementation.

Responsibility: Evaluate policy rules in order so behavior stays consistent.
Usage: Register rules and call evaluate.
Boundary: No IO or persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Optional
from typing import Tuple

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.rule import PolicyRule
from di_effect_core.policy.strategies import StrategyRegistry

# ============================================================================
# Exports
# ============================================================================

__all__ = ['PolicyEngine']

# ============================================================================
# Public API
# ============================================================================


class PolicyEngine:
    """Rule engine for policy evaluation."""

    __slots__ = ('_rules',)

    def __init__(self, rules: Optional[Iterable[PolicyRule]] = None) -> None:
        """Initialize the policy engine.

        Args:
            rules (Optional[Iterable[PolicyRule]]): Optional iterable of rules to register.
        """
        self._rules: StrategyRegistry[PolicyRule] = StrategyRegistry()
        if rules:
            for rule in rules:
                self.register(rule)

    def register(self, rule: PolicyRule, *, priority: int = 0) -> None:
        """Register a policy rule with optional priority.

        Args:
            rule (PolicyRule): Policy rule to register.
            priority (int): Priority for evaluation ordering.
        """
        self._rules.register(rule, priority=priority)

    def unregister(self, rule: PolicyRule) -> None:
        """Remove a policy rule by identity.

        Args:
            rule (PolicyRule): Policy rule to remove.
        """
        self._rules.unregister(rule)

    def clear(self) -> None:
        """Remove all policy rules."""
        self._rules.clear()

    def snapshot(self) -> Tuple[PolicyRule, ...]:
        """Return a stable snapshot of policy rules in execution order.

        Returns:
            Tuple[PolicyRule, ...]: Policy rules in execution order.
        """
        return tuple(self._rules.snapshot())

    def evaluate(self, context: PolicyContext) -> Tuple[ValidationIssue, ...]:
        """Evaluate all rules for the given context.

        Args:
            context (PolicyContext): Policy context to evaluate.

        Returns:
            Tuple[ValidationIssue, ...]: Validation issues emitted by all rules.
        """
        issues = []
        for rule in self._rules:
            issues.extend(rule.evaluate(context))
        return tuple(issues)
