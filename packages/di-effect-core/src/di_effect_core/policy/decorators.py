"""Policy decorator helpers.

Responsibility: Provide decorators for rule registration so call sites stay consistent.
Usage: Wrap rule handlers with policy_rule.
Boundary: No registration side effects outside return values.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Optional
from typing import Sequence

from di_effect_core.policy.rule import PolicyHandler
from di_effect_core.policy.rule import PolicyRule

# ============================================================================
# Exports
# ============================================================================

__all__ = ['policy_rule']

# ============================================================================
# Public API
# ============================================================================


def policy_rule(
    name: str, *, scopes: Optional[Sequence[str]] = None
) -> Callable[[PolicyHandler], PolicyRule]:
    """Decorate a handler as a PolicyRule definition.

    Args:
        name (str): Rule name to register.
        scopes (Optional[Sequence[str]]): Optional scope names the rule applies to.

    Returns:
        Callable[[PolicyHandler], PolicyRule]: Decorator that wraps a handler into a PolicyRule.
    """

    def decorator(handler: PolicyHandler) -> PolicyRule:
        return PolicyRule(name=name, handler=handler, scopes=tuple(scopes or ()))

    return decorator
