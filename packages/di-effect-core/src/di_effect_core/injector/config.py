"""Injector configuration and metrics models.

Responsibility: Define injector configuration and metric structures so behavior stays consistent.
Usage: Use to configure injector behavior and metrics.
Boundary: No resolution or execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Union

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.constants import DEFAULT_RESOLUTION_TIMEOUT_MS
from di_effect_core.constants import MAX_DEPENDENCY_GRAPH_SIZE
from di_effect_core.constants import MAX_FACTORY_EXECUTION_TIME_MS
from di_effect_core.constants import MAX_RESOLUTION_DEPTH
from di_effect_core.constants import MAX_SINGLETON_CACHE_SIZE

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DIConfig',
    'ResourceLimits',
    'ResolutionMetrics',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ResourceLimits:
    """Resource limits for dependency resolution and caching.

    Notes:
        Fields accept ``None`` to disable enforcement.

    Attributes:
        max_resolution_depth (Optional[int]): Maximum allowed dependency resolution depth.
        max_graph_size (Optional[int]): Maximum allowed dependency graph size.
        max_singletons (Optional[int]): Maximum allowed singleton cache size.
        resolution_timeout_ms (Optional[int]): Maximum total resolution time in milliseconds.
        factory_timeout_ms (Optional[int]): Maximum factory execution time in milliseconds.
    """

    max_resolution_depth: Optional[int] = MAX_RESOLUTION_DEPTH
    max_graph_size: Optional[int] = MAX_DEPENDENCY_GRAPH_SIZE
    max_singletons: Optional[int] = MAX_SINGLETON_CACHE_SIZE
    resolution_timeout_ms: Optional[int] = DEFAULT_RESOLUTION_TIMEOUT_MS
    factory_timeout_ms: Optional[int] = MAX_FACTORY_EXECUTION_TIME_MS

    def to_dict(self) -> dict:
        """Serialize limits to a dictionary.

        Returns:
            dict: Mapping of resource limit settings.
        """
        return {
            'max_resolution_depth': self.max_resolution_depth,
            'max_graph_size': self.max_graph_size,
            'max_singletons': self.max_singletons,
            'resolution_timeout_ms': self.resolution_timeout_ms,
            'factory_timeout_ms': self.factory_timeout_ms,
        }


@attrs.frozen
class DIConfig:
    """Injector configuration for compilation, caching, and limit policies.

    Attributes:
        auto_compile (bool): Whether computations should auto-compile after repeated use.
        compile_threshold (int): Invocation count that triggers compilation.
        compile_cache_size (int): Maximum number of compiled plans cached per injector.
        plan_cache_policy (str): Plan cache validation policy.
        plan_cache_auto_prune (bool): Whether stale plan cache entries should be pruned automatically.
        share_plan_cache (bool): Whether plan caches are shared across injector instances.
        use_global_cache (bool): Whether the global singleton cache is enabled.
        cache_maxsize (int): Maximum size of the runtime cache.
        cache_ttl (int): Runtime cache TTL in seconds.
        strict_markers (Union[bool, str]): Marker enforcement mode.
        diagnostics_level (str): Diagnostics verbosity level.
        map_backend_mode (Optional[str]): Optional persistent map backend override.
        limits (ResourceLimits): Resource limit settings for resolution and caching.
    """

    auto_compile: bool = True
    compile_threshold: int = 2
    compile_cache_size: int = 1000
    plan_cache_policy: str = 'valid'
    plan_cache_auto_prune: bool = False
    share_plan_cache: bool = False
    use_global_cache: bool = False
    cache_maxsize: int = 128
    cache_ttl: int = 3600
    strict_markers: Union[bool, str] = True
    diagnostics_level: str = 'summary'
    map_backend_mode: Optional[str] = None
    limits: ResourceLimits = attrs.field(factory=ResourceLimits)

    def to_dict(self) -> dict:
        """Serialize configuration to a dictionary.

        Returns:
            dict: Dictionary with configuration values.
        """
        data = {
            'auto_compile': self.auto_compile,
            'compile_threshold': self.compile_threshold,
            'compile_cache_size': self.compile_cache_size,
            'plan_cache_policy': self.plan_cache_policy,
            'plan_cache_auto_prune': self.plan_cache_auto_prune,
            'share_plan_cache': self.share_plan_cache,
            'use_global_cache': self.use_global_cache,
            'cache_maxsize': self.cache_maxsize,
            'cache_ttl': self.cache_ttl,
            'strict_markers': self.strict_markers,
            'diagnostics_level': self.diagnostics_level,
            'map_backend_mode': self.map_backend_mode,
            'limits': self.limits.to_dict(),
        }
        data.update(self.limits.to_dict())
        return data


@attrs.frozen
class ResolutionMetrics:
    """Dependency resolution performance metrics.

    Attributes:
        resolution_time_ms (float): Total resolution time in milliseconds.
        cache_hits (int): Number of cache hits.
        cache_misses (int): Number of cache misses.
        dependencies_resolved (int): Number of dependencies resolved.
        compilation_time_ms (float): Time spent compiling execution plans.
        max_stack_depth (int): Maximum resolution stack depth reached.
        graph_size (int): Current dependency graph size, in nodes.
        cache_pressure (float): Singleton cache utilization in the range 0.0 to 1.0.
        singleton_count (int): Current singleton cache size.
        max_singletons (Optional[int]): Configured singleton cache limit, or None when disabled.
    """

    resolution_time_ms: float
    cache_hits: int
    cache_misses: int
    dependencies_resolved: int
    compilation_time_ms: float
    max_stack_depth: int = 0
    graph_size: int = 0
    cache_pressure: float = 0.0
    singleton_count: int = 0
    max_singletons: Optional[int] = None

    def to_dict(self) -> dict:
        """Serialize metrics to a dictionary with hit rate.

        Returns:
            dict: Dictionary with metrics and cache hit rate.
        """
        total = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / total) if total else 0.0
        return {
            'resolution_time_ms': self.resolution_time_ms,
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'dependencies_resolved': self.dependencies_resolved,
            'compilation_time_ms': self.compilation_time_ms,
            'cache_hit_rate': hit_rate,
            'max_stack_depth': self.max_stack_depth,
            'graph_size': self.graph_size,
            'cache_pressure': self.cache_pressure,
            'singleton_count': self.singleton_count,
            'max_singletons': self.max_singletons,
        }
