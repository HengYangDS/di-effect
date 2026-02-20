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

from di_effect_compat import attrs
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
    """

    max_resolution_depth: Optional[int] = MAX_RESOLUTION_DEPTH
    max_graph_size: Optional[int] = MAX_DEPENDENCY_GRAPH_SIZE
    max_singletons: Optional[int] = MAX_SINGLETON_CACHE_SIZE
    resolution_timeout_ms: Optional[int] = DEFAULT_RESOLUTION_TIMEOUT_MS
    factory_timeout_ms: Optional[int] = MAX_FACTORY_EXECUTION_TIME_MS

    def to_dict(self) -> dict:
        """Serialize limits to a dictionary."""
        return {
            'max_resolution_depth': self.max_resolution_depth,
            'max_graph_size': self.max_graph_size,
            'max_singletons': self.max_singletons,
            'resolution_timeout_ms': self.resolution_timeout_ms,
            'factory_timeout_ms': self.factory_timeout_ms,
        }


@attrs.frozen
class DIConfig:
    """Injector configuration for compilation, caching, and limit policies."""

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
            Dictionary with configuration values.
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
        resolution_time_ms: Total resolution time in milliseconds.
        cache_hits: Number of cache hits.
        cache_misses: Number of cache misses.
        dependencies_resolved: Number of dependencies resolved.
        compilation_time_ms: Time spent compiling execution plans.
        max_stack_depth: Maximum resolution stack depth reached.
        graph_size: Current dependency graph size (number of nodes).
        cache_pressure: Singleton cache utilization (0.0-1.0).
        singleton_count: Current singleton cache size.
        max_singletons: Configured singleton cache limit (None when disabled).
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
            Dictionary with metrics and cache hit rate.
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
