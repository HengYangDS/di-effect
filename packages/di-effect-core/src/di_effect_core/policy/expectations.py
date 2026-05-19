"""Declarative policy expectation helpers.

Responsibility: Convert named expectations into policy rules so callers can keep
policy shape declarative and engine-driven.
Usage: Define PolicyExpectation rows and pass expectation_rules(...) to PolicyEngine.
Boundary: No domain-specific policy logic or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Mapping

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import issue
from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.rule import PolicyRule
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

PolicyPredicate = Callable[[PolicyContext], bool]
PolicyIssueMessage = Callable[[PolicyContext], str]

# ============================================================================
# Public API
# ============================================================================


@frozen
class PolicyExpectation:
    """Declarative expectation that can be evaluated as a policy rule."""

    name: str
    predicate: PolicyPredicate
    message: PolicyIssueMessage
    code: str | None = None
    path: tuple[str, ...] = field(factory=tuple)
    meta: Mapping[str, object] = field(factory=dict)
    level: str | None = None
    key: str | None = None
    scopes: tuple[str, ...] = field(factory=tuple)

    def evaluate(self, context: PolicyContext) -> tuple[ValidationIssue, ...]:
        """Evaluate the expectation against one policy context."""
        if self.predicate(context):
            return ()
        return (
            issue(
                self.message(context),
                code=self.code,
                path=self.path,
                meta=self.meta,
                level=self.level,
                key=self.key or self.name,
            ),
        )

    def as_rule(self) -> PolicyRule:
        """Return this expectation as a PolicyRule."""
        return PolicyRule(name=self.name, handler=self.evaluate, scopes=self.scopes)


def expectation_rules(expectations: Iterable[PolicyExpectation]) -> tuple[PolicyRule, ...]:
    """Convert policy expectations into policy rules."""
    return tuple(expectation.as_rule() for expectation in expectations)
