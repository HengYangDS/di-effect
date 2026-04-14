"""Resource limit exceptions for production safety.

Responsibility: Define exceptions for resource exhaustion and limit violations.
Usage: Raise when resource limits are exceeded to prevent system degradation.
Boundary: No recovery logic; callers decide how to handle limits.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_compat.map_backend import MapBackend as PMap
from di_effect_compat.map_backend import map_backend as pmap
from di_effect_core.exceptions.contract import ContractError

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ResourceLimitError',
    'ResolutionDepthExceededError',
    'ResolutionTimeoutError',
    'FactoryTimeoutError',
    'CacheSizeExceededError',
    'GraphSizeExceededError',
]

# ============================================================================
# Public API
# ============================================================================


class ResourceLimitError(ContractError):
    """Base exception for resource limit violations.

    Attributes:
        limit_name (str): Name of the limit that was exceeded.
        limit_value (Any): The enforced limit value.
        actual_value (Any): The value that exceeded the limit.
        context (PMap[str, Any]): Additional context for debugging.

    Enforced limits prevent:
    - Stack overflow (resolution depth)
    - Memory exhaustion (cache size, graph size)
    - Indefinite blocking (timeouts)
    """

    limit_name: str
    limit_value: Any
    actual_value: Any
    context: PMap[str, Any]

    def __init__(
        self,
        message: str,
        *,
        limit_name: str,
        limit_value: Any,
        actual_value: Any,
        context: Optional[dict] = None,
    ) -> None:
        """Initialize the resource limit error.

        Args:
            message (str): Human-readable error message.
            limit_name (str): Name of the limit that was exceeded.
            limit_value (Any): Configured limit value.
            actual_value (Any): Value that exceeded the limit.
            context (Optional[dict]): Optional structured context for debugging.
        """
        super().__init__(message)
        self.limit_name = limit_name
        self.limit_value = limit_value
        self.actual_value = actual_value
        self.context = pmap(context) if context is not None else pmap({})


class ResolutionDepthExceededError(ResourceLimitError):
    """Raised when dependency resolution exceeds maximum depth.

    This indicates either:
    1. A pathologically deep dependency graph (design smell)
    2. An infinite loop due to circular dependencies with lazy indirection


    Recovery strategies:
    - Flatten the dependency graph
    - Use lazy dependencies to break cycles
    - Increase max_resolution_depth if legitimately needed (rare)


    Example:
        >>> injector.resolve(DeepService)  # 101 levels deep
        ResolutionDepthExceededError: Resolution depth 101 exceeds limit 100
    """

    def __init__(
        self,
        depth: int,
        limit: int,
        *,
        resolution_path: Optional[list] = None,
    ) -> None:
        """Initialize a resolution depth exceeded error.

        Args:
            depth (int): Observed resolution depth.
            limit (int): Configured depth limit.
            resolution_path (Optional[list]): Optional dependency path for debugging.
        """
        resolution_path = resolution_path or []
        super().__init__(
            f'Resolution depth {depth} exceeds limit {limit}',
            limit_name='max_resolution_depth',
            limit_value=limit,
            actual_value=depth,
            context={'resolution_path': resolution_path},
        )
        self.depth = depth
        self.limit = limit
        self.resolution_path = resolution_path


class ResolutionTimeoutError(ResourceLimitError):
    """Raised when dependency resolution exceeds timeout.

    This indicates:
    - A factory function is blocking (I/O, computation)
    - Deadlock in dependency initialization
    - Resource contention (locks, network)


    Recovery strategies:
    - Move blocking operations to lazy initialization
    - Use async factories for I/O-bound work
    - Implement circuit breaker for external dependencies
    - Increase timeout if P99 latency requires it


    Example:
        >>> injector.resolve(SlowService, timeout_ms=1000)
        ResolutionTimeoutError: Resolution timed out after 1000ms
    """

    def __init__(
        self,
        timeout_ms: int,
        *,
        elapsed_ms: Optional[float] = None,
        dep_key: Optional[Any] = None,
    ) -> None:
        """Initialize a resolution timeout error.

        Args:
            timeout_ms (int): Configured timeout in milliseconds.
            elapsed_ms (Optional[float]): Optional elapsed time in milliseconds.
            dep_key (Optional[Any]): Optional dependency key being resolved.
        """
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


class FactoryTimeoutError(ResourceLimitError):
    """Raised when factory execution exceeds maximum time.

    This indicates:
    - Factory performs blocking I/O (database, network)
    - Factory has expensive computation
    - Factory is waiting on locks or resources


    Recovery strategies:
    - Move I/O to lazy initialization or background tasks
    - Cache expensive computations externally
    - Use async factories for I/O-bound work
    - Profile and optimize factory logic


    Example:
        >>> @factory_timeout(max_ms=1000)
        ... def create_service():
        ...     time.sleep(2)  # Blocking operation
        FactoryTimeoutError: Factory execution exceeded 1000ms
    """

    def __init__(
        self,
        max_time_ms: int,
        elapsed_ms: float,
        *,
        factory_name: Optional[str] = None,
        dep_key: Optional[Any] = None,
    ) -> None:
        """Initialize a factory timeout error.

        Args:
            max_time_ms (int): Configured timeout in milliseconds.
            elapsed_ms (float): Observed execution time in milliseconds.
            factory_name (Optional[str]): Optional factory name for debugging.
            dep_key (Optional[Any]): Optional dependency key being built.
        """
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


class CacheSizeExceededError(ResourceLimitError):
    """Raised when singleton cache exceeds maximum size.

    This indicates:
    - Unbounded cache growth (memory leak)
    - Too many singleton dependencies (design smell)
    - Missing cache eviction policy


    Recovery strategies:
    - Reduce number of singletons (use REQUEST scope)
    - Implement LRU eviction policy
    - Use external caching (Redis, Memcached)
    - Partition dependency graphs into smaller injectors


    Example:
        >>> injector.register(Service1, scope=Scope.SINGLETON)
        ... # 10,001st singleton
        CacheSizeExceededError: Singleton cache size 10001 exceeds limit 10000
    """

    def __init__(
        self,
        cache_size: int,
        limit: int,
    ) -> None:
        """Initialize a cache size exceeded error.

        Args:
            cache_size (int): Observed cache size.
            limit (int): Configured cache size limit.
        """
        super().__init__(
            f'Singleton cache size {cache_size} exceeds limit {limit}',
            limit_name='max_singletons',
            limit_value=limit,
            actual_value=cache_size,
        )
        self.cache_size = cache_size
        self.limit = limit


class GraphSizeExceededError(ResourceLimitError):
    """Raised when dependency graph exceeds maximum size.

    This indicates:
    - Monolithic dependency graph (design smell)
    - Missing graph partitioning
    - Potential memory exhaustion


    Recovery strategies:
    - Partition graph into multiple injectors (bounded contexts)
    - Use lazy dependencies to defer graph construction
    - Remove unnecessary dependencies
    - Increase max_graph_size if legitimately needed (rare)


    Example:
        >>> injector.register(Service1)
        ... # 10,001st dependency
        GraphSizeExceededError: Dependency graph size 10001 exceeds limit 10000
    """

    def __init__(
        self,
        graph_size: int,
        limit: int,
    ) -> None:
        """Initialize a graph size exceeded error.

        Args:
            graph_size (int): Observed graph size.
            limit (int): Configured graph size limit.
        """
        super().__init__(
            f'Dependency graph size {graph_size} exceeds limit {limit}',
            limit_name='max_graph_size',
            limit_value=limit,
            actual_value=graph_size,
        )
        self.graph_size = graph_size
        self.limit = limit
