"""Policy rule definitions.

Responsibility: Define policy rule shape and evaluation semantics so contracts stay explicit.
Usage: Create PolicyRule instances for PolicyEngine.
Boundary: No rule registration side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Iterable
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.policy.context import PolicyContext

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
    scopes: Tuple[str, ...] = field(factory=tuple)

    def applies(self, scope: Optional[str]) -> bool:
        """Return True when the rule applies to the given scope."""
        if scope is None:
            return True
        if not self.scopes:
            return True
        return scope in self.scopes

    def evaluate(self, context: PolicyContext) -> Tuple[ValidationIssue, ...]:
        """Evaluate the rule against a policy context."""
        if not self.applies(context.scope):
            return ()
        issues = self.handler(context)
        if not issues:
            return ()
        return tuple(issues)
