# Performance Troubleshooting Guide

- **Status**: Active
- **Last Updated**: 2026-02-19
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md)

---

## Common Issues

### 1. Slow Resolution Performance

**Symptoms**:

- High P99 latency (> 100ms)
- Resolution takes longer than expected
- Application feels sluggish

**Diagnosis**:

```python
import logging

logger = logging.getLogger(__name__)

service, metrics = injector.resolve_with_metrics(MyService)
logger.info("Resolution time: %sms", metrics.resolution_time_ms)
logger.info("Cache hits: %s", metrics.cache_hits)
logger.info("Cache misses: %s", metrics.cache_misses)
logger.info("Dependencies resolved: %s", metrics.dependencies_resolved)
logger.info("Max stack depth: %s", metrics.max_stack_depth)
```

**Solutions**:

#### A. Enable compilation cache

```python
from di_effect_core.injector.config import DIConfig

config = DIConfig(auto_compile=True)
injector = Injector(config=config)
```

#### B. Warm critical services

```python
# At application startup
injector.resolve(MyService)
```

#### C. Check for deep dependency chains

```python
# Logger used for warnings in this snippet.
import logging

logger = logging.getLogger(__name__)

# If max_stack_depth > 20, consider refactoring
if metrics.max_stack_depth > 20:
    logger.warning("Very deep dependency chain")
    # Refactor to flatten dependencies
```

### 2. Low Cache Hit Rate

**Symptoms**:

- Cache hit rate < 80%
- Many repeated resolutions
- High `cache_misses` count

**Diagnosis**:

```python
import logging

logger = logging.getLogger(__name__)

hit_rate = metrics.cache_hits / (metrics.cache_hits + metrics.cache_misses)
logger.info("Cache hit rate: %.1f%%", hit_rate * 100)

if hit_rate < 0.8:
    logger.warning("Low cache hit rate detected")
```

**Solutions**:

#### A. Check singleton scopes

```python
# Make sure services are registered as singletons
@attrs.define
class MyService:
    pass

# Register as singleton (default)
injector.register(MyService, MyService, scope='singleton')
```

#### B. Verify registration order

```python
# Register dependencies before dependent services
injector.register(Database, Database)  # Register first
injector.register(Repository, Repository)  # Then dependent
```

#### C. Check for dynamic dependencies

```python
# Avoid this pattern (creates new instances every time)
class BadService:
    def get_dependency(self):
        return injector.resolve(SomeService)  # Not cached

# Use this pattern instead
@attrs.define
class GoodService:
    some_service: SomeService = field()  # Injected and cached
```

### 3. Memory Growth

**Symptoms**:

- Application memory usage grows over time
- Eventually OOM errors
- `graph_size` keeps increasing

**Diagnosis**:

```python
import logging
import gc

logger = logging.getLogger(__name__)

stats = injector.dependency_graph.get_statistics()
logger.info("Graph size: %s", stats.node_count)
logger.info("Cache pressure: %.1f%%", metrics.cache_pressure * 100)

# Check for leaks
gc.collect()
logger.info("Objects: %s", len(gc.get_objects()))
```

**Solutions**:

#### A. Check for scope leaks

```python
# Ensure scoped services are properly disposed
with injector.scope() as scoped_injector:
    service = scoped_injector.resolve(ScopedService)
    # Use service
# Service disposed here
```

#### B. Limit singleton cache size

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits

config = DIConfig(
    limits=ResourceLimits(max_singletons=10000)  # Limit cache size
)
injector = Injector(config=config)
```

#### C. Review circular dependencies

```python
# Logger used for error reporting in this snippet.
import logging

logger = logging.getLogger(__name__)

# Check for cycles
try:
    injector.resolve(ServiceA)
except DependencyCycleError as e:
    logger.error("Cycle detected: %s", e)
    # Refactor to break cycle (use Lazy[T])
```

### 4. Compilation Takes Too Long

**Symptoms**:

- First resolution very slow (> 1s)
- `compilation_time_ms` high
- Startup time long

**Diagnosis**:

```python
import logging

logger = logging.getLogger(__name__)

logger.info("Compilation time: %sms", metrics.compilation_time_ms)
logger.info("Graph size: %s", metrics.graph_size)

if metrics.compilation_time_ms > 1000:
    logger.warning("Compilation taking too long")
```

**Solutions**:

#### A. Compile incrementally

```python
# Compile in stages for critical computations
plan_core = injector.compile_spec(core_computation)
plan_feature = injector.compile_spec(feature_computation)
```

#### B. Use lazy compilation

```python
config = DIConfig(auto_compile=False)
injector = Injector(config=config)

# Only compile when needed
if need_performance:
    injector.compile_spec(computation)
```

#### C. Profile compilation

```python
import cProfile

pr = cProfile.Profile()
pr.enable()

injector.compile_spec(computation)

pr.disable()
pr.print_stats(sort='cumulative')
```

### 5. Excessive Dependencies

**Symptoms**:

- `dependencies_resolved` very high
- Many transitive dependencies
- Complex dependency graph

**Diagnosis**:

```python
import logging

logger = logging.getLogger(__name__)

logger.info("Dependencies resolved: %s", metrics.dependencies_resolved)

if metrics.dependencies_resolved > 50:
    logger.warning("Too many dependencies")
```

**Solutions**:

#### A. Use dependency interfaces

```python
# Instead of depending on concrete types
class ServiceA:
    def __init__(self, db: Database, cache: Cache, logger: Logger):  # Not recommended
        ...

# Depend on interfaces/protocols
class ServiceB:
    def __init__(self, storage: StorageProtocol):  # Recommended
        # storage could be Database or Cache
        ...
```

#### B. Group related dependencies

```python
# Create a "context" object
@attrs.define
class AppContext:
    db: Database
    cache: Cache
    logger: Logger

# Depend on context
class Service:
    def __init__(self, context: AppContext):
        self.db = context.db
```

#### C. Use lazy dependencies

```python
from di_effect_core.runtime.lazy import Lazy

@attrs.define
class Service:
    # Only resolved when accessed
    optional_dep: Lazy[HeavyService] = field()

    def use_optional(self):
        if need_feature:
            return self.optional_dep.get().process()
```

### 6. Resolution Depth Exceeded

**Symptoms**:

- `ResourceLimitError` thrown
- `max_resolution_depth` exceeded
- Circular dependency suspected

**Diagnosis**:

```python
from di_effect_core.exceptions.resource import ResourceLimitError
import logging

logger = logging.getLogger(__name__)

try:
    service = injector.resolve(MyService)
except ResourceLimitError as e:
    logger.error("Limit exceeded: %s", e.limit_name)
    logger.error("Limit value: %s", e.limit_value)
    logger.error("Actual value: %s", e.actual_value)
```

**Solutions**:

#### A. Increase depth limit (temporary)

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.core import Injector

config = DIConfig(limits=ResourceLimits(max_resolution_depth=200))  # Default: 100
injector = Injector(config=config)
```

#### B. Break circular dependencies

```python
# Use Lazy[T] to break cycles
@attrs.define
class ServiceA:
    b: Lazy['ServiceB']  # Lazy reference

@attrs.define
class ServiceB:
    a: ServiceA  # Direct reference

# This works - no cycle
```

#### C. Refactor dependency chain

```python
# Flatten deep chains
# Before: A -> B -> C -> D -> E (depth 5)
# After: A -> [B, C, D, E] (depth 2 with proper design)
```

### 7. Benchmark Variance

**Symptoms**:

- Benchmark results unstable
- High standard deviation
- Inconsistent P99 values

**Diagnosis**:

```bash
pytest tests/benchmarks/ -v --benchmark-columns=min,max,mean,stddev
```

**Solutions**:

#### A. Increase warmup

```bash
pytest tests/benchmarks/ \
  --benchmark-warmup=on \
  --benchmark-warmup-iterations=10
```

#### B. Disable garbage collection

```bash
pytest tests/benchmarks/ --benchmark-disable-gc
```

#### C. Run more iterations

```bash
pytest tests/benchmarks/ \
  --benchmark-min-rounds=100 \
  --benchmark-min-time=5
```

#### D. Isolate benchmarks

```python
# Use setup/teardown to reset state
def test_resolution(benchmark):
    def setup():
        injector = Injector()
        # Fresh state
        return (injector,), {}

    benchmark.pedantic(
        lambda inj: inj.resolve(Service),
        setup=setup,
        rounds=100
    )
```

---

## Debugging Tools

### 1. Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger('di_effect')
logger.setLevel(logging.DEBUG)

# Now resolution will log detailed info
service = injector.resolve(MyService)
```

### 2. Metrics Aggregation

```python
import logging

from di_effect_core.injector.metrics import MetricsAggregator

logger = logging.getLogger(__name__)

aggregator = MetricsAggregator()

for i in range(100):
    service, metrics = injector.resolve_with_metrics(MyService)
    aggregator.record(metrics)

summary = aggregator.summary()
logger.info("P50: %sms", summary.p50_resolution_time_ms)
logger.info("P95: %sms", summary.p95_resolution_time_ms)
logger.info("P99: %sms", summary.p99_resolution_time_ms)
logger.info("Max: %sms", summary.max_resolution_time_ms)
```

### 3. Profile Resolution

```python
import cProfile
import pstats

pr = cProfile.Profile()
pr.enable()

for _ in range(1000):
    service = injector.resolve(MyService)

pr.disable()

stats = pstats.Stats(pr)
stats.sort_stats('cumulative')
stats.print_stats(20)  # Top 20 functions
```

### 4. Memory Profiling

```python
from memory_profiler import profile

@profile
def resolve_many():
    for _ in range(1000):
        service = injector.resolve(MyService)

resolve_many()
```

---

## Performance Checklist

Before deploying to production:

- [ ] **Compilation**: `auto_compile=True` enabled
- [ ] **Caching**: Cache hit rate > 80%
- [ ] **Latency**: P99 resolution < 50ms
- [ ] **Memory**: No memory leaks observed
- [ ] **Graph size**: < 1000 dependencies
- [ ] **Depth**: Max stack depth < 20
- [ ] **Benchmarks**: All benchmarks passing
- [ ] **Monitoring**: Metrics exported
- [ ] **Alerts**: Performance alerts configured

---

## Getting Help

### 1. Gather Information

```python
# Run diagnostics
from di_effect_core.injector.diagnostics import print_diagnostics

print_diagnostics(injector)
```

### 2. Share Metrics

```python
import logging

logger = logging.getLogger(__name__)

service, metrics = injector.resolve_with_metrics(MyService)
logger.info("Metrics: %s", metrics)
```

### 3. Create Minimal Reproducer

```python
# Minimal example that reproduces issue
from di_effect_core.injector.core import Injector
import attrs

@attrs.define
class SlowService:
    # ... minimal code to reproduce
    pass

injector = Injector()
injector.register(SlowService, SlowService)

# This is slow (include timing)
service = injector.resolve(SlowService)
```

---

## See Also

- [Benchmark Guide](01_BENCHMARKS.md)
- [Resource Limits](02_RESOURCE_LIMITS_TUNING.md)
- [Metrics Aggregation](03_METRICS_AGGREGATION.md)
- [CI Integration](04_CI_INTEGRATION.md)
- [Monitoring](05_MONITORING_INTEGRATION.md)
