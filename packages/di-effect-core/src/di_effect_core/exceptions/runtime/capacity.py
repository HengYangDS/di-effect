"""Runtime capacity limit exceptions.

Responsibility: Define cache and dependency-graph capacity violations.
Usage: Raise when runtime state growth exceeds configured safety bounds.
Boundary: Exception definitions only; enforcement remains in graph and scope modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.runtime.limit import ResourceLimitError

# ============================================================================
# Exceptions
# ============================================================================


class CacheSizeExceededError(ResourceLimitError):
    """Raised when singleton cache exceeds maximum size."""

    default_code = "DI-LIMIT-003"

    def __init__(  # noqa: D107
        self,
        cache_size: int,
        limit: int,
    ) -> None:
        super().__init__(
            f"Singleton cache size {cache_size} exceeds limit {limit}",
            limit_name="max_singletons",
            limit_value=limit,
            actual_value=cache_size,
        )
        self.cache_size = cache_size
        self.limit = limit


class GraphSizeExceededError(ResourceLimitError):
    """Raised when dependency graph exceeds maximum size."""

    default_code = "DI-LIMIT-002"

    def __init__(  # noqa: D107
        self,
        graph_size: int,
        limit: int,
    ) -> None:
        super().__init__(
            f"Dependency graph size {graph_size} exceeds limit {limit}",
            limit_name="max_graph_size",
            limit_value=limit,
            actual_value=graph_size,
        )
        self.graph_size = graph_size
        self.limit = limit
