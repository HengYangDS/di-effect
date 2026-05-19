"""Policy decorator helpers.

Responsibility: Provide decorators for rule registration so call sites stay consistent.
Usage: Wrap rule handlers with policy_rule.
Boundary: No registration side effects outside return values.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence

from di_effect_core.policy.rule import PolicyHandler
from di_effect_core.policy.rule import PolicyRule

# ============================================================================
# Public API
# ============================================================================


def policy_rule(
    name: str, *, scopes: Sequence[str] | None = None
) -> Callable[[PolicyHandler], PolicyRule]:
    """Decorate a handler as a PolicyRule definition."""

    def decorator(handler: PolicyHandler) -> PolicyRule:
        return PolicyRule(name=name, handler=handler, scopes=tuple(scopes or ()))

    return decorator
