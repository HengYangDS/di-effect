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
    """Inputs for policy evaluation.

    Attributes:
        data (Mapping[str, object]): Primary data inspected by policy rules.
        scope (Optional[str]): Optional scope name used for rule filtering.
        strict (bool): Whether policy evaluation should treat warnings as hard failures.
        meta (Mapping[str, object]): Supplemental metadata for policy evaluation.
    """

    data: Mapping[str, object]
    scope: Optional[str] = None
    strict: bool = False
    meta: Mapping[str, object] = field(factory=dict)

    def get(self, key: str, default: Optional[object] = None) -> Optional[object]:
        """Return a value from the context data mapping.

        Args:
            key (str): Lookup key.
            default (Optional[object]): Default value when missing.

        Returns:
            Optional[object]: Context value or default.
        """
        return self.data.get(key, default)
