---
subject: di-effect:guides:perf:troubleshooting
role: how-to
state: canonical
relations:
  part_of: README.md
---

# Performance Troubleshooting Guide

How to measure what an injector does, and what to change when resolution is slow, memory grows or
plan compilation costs too much. Every example runs as written.

## Measure First

`Injector.resolve_with_metrics(key)` returns the instance and a `ResolutionMetrics` object:

| Field                                                 | Meaning                                                                                                                                                                          |
| ----------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `resolution_time_ms`                                  | The time of this resolve                                                                                                                                                         |
| `cache_hits`, `cache_misses`                          | One hit when the instance is in the cache of its scope after the resolve, otherwise one miss. A singleton counts as a hit on its first resolve too; a transient is always a miss |
| `max_stack_depth`                                     | The length of the longest dependency chain built in this resolve; 1 when the instance came from the cache                                                                        |
| `graph_size`                                          | The number of keys in the dependency graph                                                                                                                                       |
| `singleton_count`, `max_singletons`, `cache_pressure` | The singleton instances held, their limit, and the first divided by the second                                                                                                   |

`dependencies_resolved` is always 1 and `compilation_time_ms` always 0.0 for a resolve.

```python
import logging

from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)


class Storage:
    pass


class Report:
    def __init__(self, storage: Inject[Storage]) -> None:
        self.storage = storage


injector = Injector()
injector.register(Storage)
injector.register(Report, scope=Scope.TRANSIENT)

report, metrics = injector.resolve_with_metrics(Report)
logger.info("Resolution time: %.3f ms", metrics.resolution_time_ms)
logger.info("Cache hits: %s, misses: %s", metrics.cache_hits, metrics.cache_misses)
logger.info("Max stack depth: %s", metrics.max_stack_depth)
logger.info("Graph size: %s", metrics.graph_size)
assert (metrics.cache_hits, metrics.cache_misses) == (0, 1)
```

`Injector.run_with_metrics(computation, **params)` returns the `Result` and a `ResolutionMetrics`
for the run:

- `dependencies_resolved` counts the dependencies of the computation that the caller did not pass.
- `cache_hits` and `cache_misses` say how many of those were in the cache of their scope before the
  run.
- `compilation_time_ms` is the compile time of the plan in use, and 0.0 while no plan exists.
- The depth, graph and singleton fields stay at their defaults.

## Slow Resolution

- **A transient dependency is rebuilt on every resolve.** Its metrics show a miss each time.
  Register it with `Scope.SINGLETON`, the default scope of `register`, when one instance can be
  shared.
- **The first resolve of a singleton builds its whole chain.** Resolve the service once at startup,
  and later resolves return the cached instance.
- **An expensive dependency is built although it is rarely used.** Mark it `Lazy`: it is built on
  the first `get()`.

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.lazy import Lazy

created: list[str] = []


class HeavyService:
    def __init__(self) -> None:
        created.append("heavy")


class Service:
    def __init__(self, heavy: Lazy[Inject[HeavyService]]) -> None:
        self.heavy = heavy


injector = Injector()
injector.register(HeavyService)
injector.register(Service)

service = injector.resolve(Service)
assert created == []
service.heavy.get()
assert created == ["heavy"]
```

`DIConfig(auto_compile=...)` does not change `resolve`: plans are compiled for computations that
`run` executes.

## Memory Growth

- **Singletons accumulate.** `singleton_count` and `cache_pressure` show how many the injector
  holds. [Resource Limits Tuning](resource-limits-tuning.md) describes `max_singletons`.
- **An object that belongs to one request is a singleton.** Give it `Scope.REQUEST` and resolve it
  inside `injector.scope()`. A provider that must release the object releases it after `yield`; when
  the block exits, the scope runs that code once for each instance it created, the last created
  first. The scope does not call `close()` or `__exit__` on an instance by itself.

```python
from collections.abc import Generator

from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


class Connection:
    def __init__(self) -> None:
        self.open = True

    def close(self) -> None:
        self.open = False


def open_connection() -> Generator[Connection, None, None]:
    connection = Connection()
    yield connection
    connection.close()


injector = Injector()
injector.register(Connection, open_connection, scope=Scope.REQUEST)

with injector.scope():
    connection = injector.resolve(Connection)
    assert connection is injector.resolve(Connection)

assert connection.open is False
```

## Plan Compilation

By default the injector compiles a plan on the second run of a computation, and later runs execute
the cached plan ([DR-0013](../../decisions/dr-0013-progressive-compilation.md)).
`DIConfig(compile_threshold=...)` sets the run that compiles. With `DIConfig(auto_compile=False)`
nothing is compiled during `run`; `compile_spec` returns a plan, which the plan cache does not keep,
and `run_plan` executes it.

```python
from di_effect_core.computation.core import Computation
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.result.base import Result


class Storage:
    pass


@Computation.from_function
def count_rows(table: Param[str], storage: Inject[Storage]) -> Result[Exception, int]:
    return Result.success(len(table))


# Default: the second run compiles the plan, and the third run executes the cached plan.
injector = Injector()
injector.register(Storage)
for _ in range(3):
    result, metrics = injector.run_with_metrics(count_rows, table="orders")
assert metrics.compilation_time_ms > 0
assert injector.plan_cache_stats().hits == 1

# Explicit: no automatic compilation; compile once and run the plan.
manual = Injector(config=DIConfig(auto_compile=False))
manual.register(Storage)
plan = manual.compile_spec(count_rows)
assert manual.run_plan(plan, {"table": "orders"}).unwrap() == 6
```

## Tools

### Aggregate Metrics

`MetricsAggregator` collects `ResolutionMetrics` objects and computes totals, maxima, the average
cache hit rate and the 50th, 95th and 99th percentile of the resolution time.

```python
import logging

from di_effect_core.injector.metrics import MetricsAggregator
from di_effect_core.injector.variants.core import Injector

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)


class Service:
    pass


injector = Injector()
injector.register(Service)

aggregator = MetricsAggregator()
for _ in range(100):
    _, metrics = injector.resolve_with_metrics(Service)
    aggregator.record(metrics)

summary = aggregator.summary()
logger.info("P50: %.4f ms", summary.p50_resolution_time_ms)
logger.info("P95: %.4f ms", summary.p95_resolution_time_ms)
logger.info("P99: %.4f ms", summary.p99_resolution_time_ms)
logger.info("Cache hit rate: %.0f%%", summary.avg_cache_hit_rate * 100)
assert summary.total_operations == 100
```

### Profile Resolution

```python
import cProfile
import pstats

from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


class Service:
    pass


injector = Injector()
injector.register(Service, scope=Scope.TRANSIENT)

profiler = cProfile.Profile()
profiler.enable()
for _ in range(1000):
    injector.resolve(Service)
profiler.disable()

pstats.Stats(profiler).sort_stats("cumulative").print_stats(10)
```

### Diagnostics Snapshot

`Injector.diagnostics()` returns a dictionary with the configuration, the registered keys, the graph
statistics, both versions and the plan-cache statistics.

```python
from di_effect_core.injector.variants.core import Injector


class Service:
    pass


injector = Injector()
injector.register(Service)

snapshot = injector.diagnostics()
assert snapshot["registered"] == ["Service"]
assert snapshot["config"]["auto_compile"] is True
```

`di-effect doctor graph --factory module:attribute` reports that snapshot for the injector the
factory returns, and `di-effect doctor plan --factory module:attribute` reports its plan cache.

### Events

The core does not log a resolve. An injector sends `di.resolve.start`, `di.resolve.end` and
`di.resolve.error` events to its hook manager; "Data-Only Hooks for Debugging" in
[Application Patterns](../usage/application-patterns.md) shows a plugin that receives them.

## See Also

- [Benchmark Guide](benchmarks.md)
- [Resource Limits Tuning](resource-limits-tuning.md): the three enforced limits and their errors.
- [Best Practices and Troubleshooting](../usage/migration-guide/best-practices-and-troubleshooting.md):
  a missing registration, a dependency cycle and an unmarked parameter.
