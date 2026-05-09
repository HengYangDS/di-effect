"""Runtime timeout exceptions.

Responsibility: Define timeout failures for resolution and factory execution.
Usage: Raise when runtime work exceeds configured latency bounds.
Boundary: Exception definitions only; timeout enforcement remains in runtime callers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.exceptions.runtime._resource_limit import _ResourceLimitError

# ============================================================================
# Exceptions
# ============================================================================


class ResolutionTimeoutError(_ResourceLimitError):
    """Raised when dependency resolution exceeds timeout."""

    def __init__(  # noqa: D107
        self,
        timeout_ms: int,
        *,
        elapsed_ms: Optional[float] = None,
        dep_key: Optional[object] = None,
    ) -> None:
        super().__init__(
            f'Resolution timed out after {timeout_ms}ms',
            limit_name='resolution_timeout_ms',
            limit_value=timeout_ms,
            actual_value=timeout_ms if elapsed_ms is None else elapsed_ms,
            context={'dep_key': str(dep_key) if dep_key else None},
        )
        self.timeout_ms = timeout_ms
        self.elapsed_ms = elapsed_ms
        self.dep_key = dep_key


class FactoryTimeoutError(_ResourceLimitError):
    """Raised when factory execution exceeds maximum time."""

    def __init__(  # noqa: D107
        self,
        max_time_ms: int,
        elapsed_ms: float,
        *,
        factory_name: Optional[str] = None,
        dep_key: Optional[object] = None,
    ) -> None:
        super().__init__(
            f'Factory execution exceeded {max_time_ms}ms (took {elapsed_ms:.1f}ms)',
            limit_name='factory_timeout_ms',
            limit_value=max_time_ms,
            actual_value=elapsed_ms,
            context={
                'factory_name': factory_name,
                'dep_key': str(dep_key) if dep_key else None,
            },
        )
        self.max_time_ms = max_time_ms
        self.elapsed_ms = elapsed_ms
        self.factory_name = factory_name
        self.dep_key = dep_key
