# Resource Limits Tuning Guide

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Performance Guides Index](README.md)

## Overview

The di-effect framework enforces resource limits to prevent production failures from unbounded
growth, stack overflow, and indefinite blocking. This guide explains how to tune these limits for
your production environment.

______________________________________________________________________

## Default Limits

| Limit                   | Default | Purpose                                               |
| ----------------------- | ------- | ----------------------------------------------------- |
| `max_resolution_depth`  | 100     | Prevent stack overflow from deep dependency chains    |
| `max_graph_size`        | 10,000  | Prevent memory exhaustion from unbounded graphs       |
| `max_singletons`        | 10,000  | Prevent memory exhaustion from singleton cache growth |
| `resolution_timeout_ms` | 30,000  | Guidance for wrappers (core does not enforce)         |
| `factory_timeout_ms`    | 5,000   | Guidance for wrappers (core does not enforce)         |

______________________________________________________________________

## Configuration Methods

### Method 1: DIConfig (Recommended)

Configure limits per injector instance:

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.core import Injector

config = DIConfig(
    limits=ResourceLimits(
        max_resolution_depth=150,
        max_graph_size=20000,
        max_singletons=20000,
        resolution_timeout_ms=60000,
        factory_timeout_ms=8000,
    )
)
injector = Injector(config=config)
```

### Method 2: Environment Variables (Manual)

Map environment variables into DIConfig explicitly:

```python
import os

from di_effect_core.constants import DEFAULT_RESOLUTION_TIMEOUT_MS
from di_effect_core.constants import MAX_DEPENDENCY_GRAPH_SIZE
from di_effect_core.constants import MAX_FACTORY_EXECUTION_TIME_MS
from di_effect_core.constants import MAX_RESOLUTION_DEPTH
from di_effect_core.constants import MAX_SINGLETON_CACHE_SIZE
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.core import Injector

config = DIConfig(
    limits=ResourceLimits(
        max_resolution_depth=int(
            os.getenv("DI_MAX_RESOLUTION_DEPTH", MAX_RESOLUTION_DEPTH)
        ),
        max_graph_size=int(os.getenv("DI_MAX_GRAPH_SIZE", MAX_DEPENDENCY_GRAPH_SIZE)),
        max_singletons=int(os.getenv("DI_MAX_CACHE_SIZE", MAX_SINGLETON_CACHE_SIZE)),
        resolution_timeout_ms=int(
            os.getenv("DI_RESOLUTION_TIMEOUT_MS", DEFAULT_RESOLUTION_TIMEOUT_MS)
        ),
        factory_timeout_ms=int(
            os.getenv("DI_MAX_FACTORY_TIME_MS", MAX_FACTORY_EXECUTION_TIME_MS)
        ),
    )
)
injector = Injector(config=config)
```

### Method 3: Disable Limits (Explicit)

Disable enforcement by setting limits to `None` (not recommended in production):

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.core import Injector

config = DIConfig(
    limits=ResourceLimits(
        max_resolution_depth=None,
        max_graph_size=None,
        max_singletons=None,
    )
)
injector = Injector(config=config)
```

______________________________________________________________________

## Tuning Guidelines

### Resolution Depth Limit

**Symptom**: `ResolutionDepthExceededError` during dependency resolution.

**Analysis**:

1. Review the `resolution_path` in the error to identify the dependency chain
1. Check for circular dependencies with lazy indirection
1. Consider if your architecture genuinely requires deep nesting (>100 levels is a design smell)

**Tuning**:

- **Increase limit**: If you have legitimately deep graphs (rare)
- **Refactor**: Flatten dependency hierarchies using composition
- **Use lazy**: Break deep chains with `Lazy[T]` dependencies

```python
# Example: Deep but legitimate hierarchy
# Infrastructure -> Domain -> Application -> Presentation -> HTTP -> Routes
# Depth: ~50 levels

config = DIConfig(limits=ResourceLimits(max_resolution_depth=75))  # 50% headroom
injector = Injector(config=config)
```

### Graph Size Limit

**Symptom**: `GraphSizeExceededError` during registration.

**Analysis**:

1. Review total number of registered dependencies
1. Identify if you have unbounded registration loops
1. Consider if monolithic graph should be partitioned

**Tuning**:

- **Increase limit**: For large microservices or modular monoliths
- **Partition**: Split into multiple injectors by bounded context
- **Lazy registration**: Register dependencies on-demand

```python
# Example: Large microservice with 5,000 dependencies
config = DIConfig(limits=ResourceLimits(max_graph_size=7500))  # 50% headroom
injector = Injector(config=config)
```

### Cache Size Limit

**Symptom**: `CacheSizeExceededError` during singleton creation.

**Analysis**:

1. Count singleton-scoped dependencies in your registry
1. Identify if singletons are being created dynamically (anti-pattern)
1. Review if REQUEST-scoped would be more appropriate

**Tuning**:

- **Increase limit**: For frameworks with many singletons
- **Use REQUEST scope**: For per-request dependencies
- **External cache**: Use Redis/Memcached for large datasets

```python
# Example: Framework with 3,000 singleton services
config = DIConfig(limits=ResourceLimits(max_singletons=5000))  # 67% headroom
injector = Injector(config=config)
```

### Factory Execution Time Limit

**Symptom**: `FactoryTimeoutError` during dependency creation.

**Note**: Core does not enforce factory timeouts; this error is raised by timeout wrappers in
di-effect-perf or custom application guards.

**Analysis**:

1. Profile factory functions to identify slow operations
1. Check for blocking I/O (database, network, file system)
1. Review if factory should be async or lazy

**Tuning**:

- **Increase limit**: For P99 latency requirements (add safety margin)
- **Use async**: Move to `async def` factories for I/O-bound work
- **Lazy initialization**: Defer expensive setup to first use

```python
# Example: Factory with 2s P99 latency (database connection pools)
config = DIConfig(limits=ResourceLimits(factory_timeout_ms=3000))  # 50% safety margin
injector = Injector(config=config)
```

______________________________________________________________________

## Observability

### Monitoring Metrics

Use `Injector.resolve_with_metrics()` to track resource utilization:

```python
import logging

from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)

config = DIConfig(
    limits=ResourceLimits(
        max_resolution_depth=150,
        max_graph_size=20000,
        max_singletons=20000,
    )
)
injector = Injector(config=config)
instance, metrics = injector.resolve_with_metrics(MyService)

logger.info(
    "Resolution depth: %s/%s",
    metrics.max_stack_depth,
    config.limits.max_resolution_depth,
)
logger.info("Graph size: %s/%s", metrics.graph_size, config.limits.max_graph_size)
logger.info("Singletons: %s/%s", metrics.singleton_count, config.limits.max_singletons)
if metrics.max_singletons:
    logger.info("Cache pressure: %.1f%%", metrics.cache_pressure * 100)  # 0.0-1.0
else:
    logger.info("Cache pressure: disabled (max_singletons=None)")
logger.info("Resolution time: %.2fms", metrics.resolution_time_ms)
```

### Alert Thresholds

Set up monitoring alerts when metrics approach limits:

```python
def check_resource_pressure(metrics: ResolutionMetrics, config: DIConfig) -> None:
    """Alert if resource usage exceeds 80% of limits."""
    if (
        config.limits.max_resolution_depth
        and metrics.max_stack_depth / config.limits.max_resolution_depth > 0.8
    ):
        log.warning("Resolution depth at 80% of limit")

    if (
        config.limits.max_graph_size
        and metrics.graph_size / config.limits.max_graph_size > 0.8
    ):
        log.warning("Graph size at 80% of limit")

    if (
        config.limits.max_singletons
        and metrics.singleton_count / config.limits.max_singletons > 0.8
    ):
        log.warning("Singleton cache at 80% of limit")
```

______________________________________________________________________

## Production Recommendations

### Conservative (Default)

Use default limits for most applications:

```python
# No configuration needed - defaults are conservative
pass
```

### High-Scale Web Service

Increase limits for large microservices:

```python
config = DIConfig(
    limits=ResourceLimits(
        max_resolution_depth=150,
        max_graph_size=20000,
        max_singletons=20000,
        factory_timeout_ms=10000,
    )
)
injector = Injector(config=config)
```

### Serverless / Lambda

Tighten limits for short-lived environments:

```python
config = DIConfig(
    limits=ResourceLimits(
        max_resolution_depth=50,
        max_graph_size=5000,
        max_singletons=5000,
        factory_timeout_ms=2000,
    )
)
injector = Injector(config=config)
```

### Development / Testing

Disable limits for development (not recommended for production):

```python
config = DIConfig(
    limits=ResourceLimits(
        max_resolution_depth=None,
        max_graph_size=None,
        max_singletons=None,
    )
)
injector = Injector(config=config)
```

______________________________________________________________________

## Troubleshooting

### Error: Resolution depth exceeded

**Root cause**: Dependency chain too deep or circular with lazy indirection.

**Solution**:

1. Review `resolution_path` from error
1. Flatten hierarchy or use composition
1. If legitimate, increase limit with 50% headroom

### Error: Graph size exceeded

**Root cause**: Too many dependencies or unbounded registration.

**Solution**:

1. Audit total registrations: `len(injector.registry.all_keys())`
1. Partition into multiple injectors by domain
1. If monolithic is required, increase limit

### Error: Cache size exceeded

**Root cause**: Too many singleton instances.

**Solution**:

1. Count singletons: `sum(1 for reg in registry if reg.scope == Scope.SINGLETON)`
1. Convert appropriate singletons to REQUEST scope
1. Use external caching for large datasets

### Error: Factory timeout

**Root cause**: Blocking I/O in factory function (when a timeout wrapper is applied).

**Solution**:

1. Profile factory with `time.perf_counter()`
1. Move blocking ops to lazy initialization
1. Use async factories for I/O-bound work

______________________________________________________________________

## Best Practices

1. **Monitor in production**: Track metrics before tuning
1. **Add headroom**: Set limits 50-100% above observed peak usage
1. **Tune incrementally**: Increase limits gradually based on data
1. **Review architecture**: High limits may indicate design issues
1. **Test limits**: Validate tuning with load tests before production
1. **Document changes**: Record why limits were adjusted

______________________________________________________________________

## Reference

### Environment Variables

- `DI_MAX_RESOLUTION_DEPTH`: Maximum dependency resolution depth (default: 100)
- `DI_MAX_GRAPH_SIZE`: Maximum number of dependencies (default: 10,000)
- `DI_MAX_CACHE_SIZE`: Maximum singleton cache size (default: 10,000)
- `DI_RESOLUTION_TIMEOUT_MS`: Resolution timeout guidance (default: 30,000)
- `DI_MAX_FACTORY_TIME_MS`: Maximum factory execution time (default: 5,000)

### API Reference

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.core import Injector

# Create custom limits
config = DIConfig(
    limits=ResourceLimits(
        max_resolution_depth=150,
        max_graph_size=20000,
        max_singletons=20000,
        factory_timeout_ms=8000,
    )
)
injector = Injector(config=config)

# Serialize
config_dict = config.to_dict()
```

______________________________________________________________________

## See Also

- [Architecture Decision Record: Resource
  Limits](../../adr/accepted/adr-036-resource-limits-placement.md)
- Resource Limit Exceptions:
  [`packages/di-effect-core/src/di_effect_core/exceptions/resource.py`](../../../packages/di-effect-core/src/di_effect_core/exceptions/resource.py)
- [Benchmark Guide](benchmarks.md)
- [Metrics Aggregation Guide](metrics-aggregation.md)
