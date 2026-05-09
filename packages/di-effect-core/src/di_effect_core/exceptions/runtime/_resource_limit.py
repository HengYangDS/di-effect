"""Runtime resource limit base exception.

Responsibility: define the private base error for runtime resource limit violations.
Usage: subclass within runtime exception modules only.
Boundary: base exception state only; concrete error variants live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.exceptions.configuration.violation import ContractError

# ============================================================================
# Private Helpers
# ============================================================================


class _ResourceLimitError(ContractError):
    """Base exception for runtime resource limit violations."""

    limit_name: str
    limit_value: object
    actual_value: object
    context: MapBackend[str, object]

    def __init__(
        self,
        message: str,
        *,
        limit_name: str,
        limit_value: object,
        actual_value: object,
        context: Optional[dict] = None,
    ) -> None:
        super().__init__(message)
        self.limit_name = limit_name
        self.limit_value = limit_value
        self.actual_value = actual_value
        self.context = map_backend(context) if context is not None else map_backend({})
