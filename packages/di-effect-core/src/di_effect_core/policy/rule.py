"""Policy rule definitions.

Responsibility: Define policy rule shape and evaluation semantics so contracts stay explicit.
Usage: Create PolicyRule instances for PolicyEngine.
Boundary: No rule registration side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.policy.context import PolicyContext
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

PolicyHandler = Callable[[PolicyContext], Iterable[ValidationIssue]]

# ============================================================================
# Public API
# ============================================================================


@frozen
class PolicyRule:
    """Policy rule with optional scope filtering."""

    name: str
    handler: PolicyHandler
    scopes: tuple[str, ...] = field(factory=tuple)

    def applies(self, scope: str | None) -> bool:
        """Return True when the rule applies to the given scope."""
        if scope is None:
            return True
        if not self.scopes:
            return True
        return scope in self.scopes

    def evaluate(self, context: PolicyContext) -> tuple[ValidationIssue, ...]:
        """Evaluate the rule against a policy context."""
        if not self.applies(context.scope):
            return ()
        issues = self.handler(context)
        if not issues:
            return ()
        return tuple(issues)
