"""Policy evaluation context.

Responsibility: Define the inputs used for policy evaluation so evaluation stays consistent.
Usage: Pass to PolicyEngine for rule evaluation.
Boundary: No rule logic or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = ['PolicyContext']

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
        """Return a value from the context data mapping.

        Args:
            key: Lookup key.
            default: Default value when missing.

        Returns:
            Context value or default.
        """
        return self.data.get(key, default)
