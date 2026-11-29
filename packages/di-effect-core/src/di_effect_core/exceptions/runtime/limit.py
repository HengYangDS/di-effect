"""Runtime resource limit base exception.

Responsibility: Define the public category of the errors that a runtime resource limit raises.
Usage: Catch to handle every limit error; subclass within runtime exception modules.
Boundary: Base exception state only; concrete errors live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.base import Error

# ============================================================================
# Exceptions
# ============================================================================


class ResourceLimitError(Error):
    """Base exception for runtime resource limit violations."""

    limit_name: str
    limit_value: object
    actual_value: object

    def __init__(
        self,
        message: str,
        *,
        limit_name: str,
        limit_value: object,
        actual_value: object,
        context: dict | None = None,
    ) -> None:
        """Initialize the error with the limit, its value and the value that exceeded it."""
        super().__init__(message, **(context or {}))
        self.limit_name = limit_name
        self.limit_value = limit_value
        self.actual_value = actual_value
