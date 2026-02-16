"""Policy rule engine and registry."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.strategies import StrategyRegistry
from di_effect_core.validation import ValidationIssue

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PolicyContext',
    'PolicyEngine',
    'PolicyRule',
    'policy_rule',
]

# ============================================================================
# Types and Constants
# ============================================================================

PolicyHandler = Callable[['PolicyContext'], Iterable[ValidationIssue]]

# ============================================================================
# Public API
# ============================================================================


@frozen
class PolicyContext:
    """Inputs for policy evaluation."""

    data: Mapping[str, object]
    scope: Optional[str] = None
    strict: bool = False
    meta: Mapping[str, object] = field(factory=dict)

    def get(self, key: str, default: Optional[object] = None) -> Optional[object]:
        return self.data.get(key, default)


@frozen
class PolicyRule:
    """Policy rule with optional scope filtering."""

    name: str
    handler: PolicyHandler
    scopes: Tuple[str, ...] = field(factory=tuple)

    def applies(self, scope: Optional[str]) -> bool:
        if scope is None:
            return True
        if not self.scopes:
            return True
        return scope in self.scopes

    def evaluate(self, context: PolicyContext) -> Tuple[ValidationIssue, ...]:
        if not self.applies(context.scope):
            return ()
        issues = self.handler(context)
        if not issues:
            return ()
        return tuple(issues)


class PolicyEngine:
    """Rule engine for policy evaluation."""

    __slots__ = ('_rules',)

    def __init__(self, rules: Optional[Iterable[PolicyRule]] = None) -> None:
        self._rules: StrategyRegistry[PolicyRule] = StrategyRegistry()
        if rules:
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

    def snapshot(self) -> Tuple[PolicyRule, ...]:
        """Return a stable snapshot of policy rules in execution order."""
        return tuple(self._rules.snapshot())

    def evaluate(self, context: PolicyContext) -> Tuple[ValidationIssue, ...]:
        """Evaluate all rules for the given context."""
        issues = []
        for rule in self._rules:
            issues.extend(rule.evaluate(context))
        return tuple(issues)


def policy_rule(
    name: str, *, scopes: Optional[Sequence[str]] = None
) -> Callable[[PolicyHandler], PolicyRule]:
    """Decorator to register a policy rule definition."""

    def decorator(handler: PolicyHandler) -> PolicyRule:
        return PolicyRule(name=name, handler=handler, scopes=tuple(scopes or ()))

    return decorator
