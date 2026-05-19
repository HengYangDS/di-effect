"""Policy evaluation context.

Responsibility: Define the inputs used for policy evaluation so evaluation stays consistent.
Usage: Pass to PolicyEngine for rule evaluation.
Boundary: No rule logic or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PolicyContext:
    """Inputs for policy evaluation."""

    data: Mapping[str, object]
    scope: str | None = None
    strict: bool = False
    meta: Mapping[str, object] = field(factory=dict)

    def get(self, key: str, default: object | None = None) -> object | None:
        """Return a value from the context data mapping."""
        return self.data.get(key, default)
