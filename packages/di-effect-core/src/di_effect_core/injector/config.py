"""Injector configuration and metrics models.

Responsibility: Define injector configuration and metric structures so behavior stays consistent.
Usage: Use to configure injector behavior and metrics.
Boundary: No resolution or execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Union

from di_effect_compat import attrs

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DIConfig',
    'ResolutionMetrics',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class DIConfig:
    """Injector configuration."""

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

    def to_dict(self) -> dict:
        """Serialize configuration to a dictionary.

        Returns:
            Dictionary with configuration values.
        """
        return {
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
        }


@attrs.frozen
class ResolutionMetrics:
    """Dependency resolution performance metrics."""

    resolution_time_ms: float
    cache_hits: int
    cache_misses: int
    dependencies_resolved: int
    compilation_time_ms: float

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
        }
