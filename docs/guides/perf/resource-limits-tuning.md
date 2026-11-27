---
subject: di-effect:guides:perf:resource-limits-tuning
role: how-to
state: active
relations:
  part_of: README.md
---

# Resource Limits Tuning Guide

An injector carries five resource limits. Three are enforced: the resolution depth, the size of the
dependency graph and the number of singletons. The two timeout fields are stored and not enforced.
[DR-0036](../../decisions/dr-0036-resource-limits-placement.md) keeps the reasons.

## Default Limits

| Limit                   | Default | Enforced | What it bounds                                                         |
| ----------------------- | ------- | -------- | ---------------------------------------------------------------------- |
| `max_resolution_depth`  | 100     | Yes      | The length of the dependency chain of one resolve                      |
| `max_graph_size`        | 10,000  | Yes      | The number of keys in the dependency graph                             |
| `max_singletons`        | 10,000  | Yes      | The number of singleton instances the injector holds                   |
| `resolution_timeout_ms` | 30,000  | No       | Nothing: the injector only checks that the value is positive or `None` |
| `factory_timeout_ms`    | 5,000   | No       | Nothing: the injector only checks that the value is positive or `None` |

The defaults are the constants of
[`constants.py`](../../../packages/di-effect-core/src/di_effect_core/constants.py), and
`ResourceLimits` and `DIConfig` are in
[`injector/config.py`](../../../packages/di-effect-core/src/di_effect_core/injector/config.py). A
limit that is zero or negative makes the `Injector` constructor raise `ValueError`.

## Configuration

### In Code

Set the limits per injector:

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.variants.core import Injector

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

`config.to_dict()` returns the configuration, with the limits, as a dictionary.

### From The Environment

The core reads no environment variable for the limits. Map names of your own into `DIConfig`:

```python
import os

from di_effect_core.constants import DEFAULT_RESOLUTION_TIMEOUT_MS
from di_effect_core.constants import MAX_DEPENDENCY_GRAPH_SIZE
from di_effect_core.constants import MAX_FACTORY_EXECUTION_TIME_MS
from di_effect_core.constants import MAX_RESOLUTION_DEPTH
from di_effect_core.constants import MAX_SINGLETON_CACHE_SIZE
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.variants.core import Injector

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

### Without Limits

`None` disables a limit:

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.variants.core import Injector

config = DIConfig(
    limits=ResourceLimits(
        max_resolution_depth=None,
        max_graph_size=None,
        max_singletons=None,
    )
)
injector = Injector(config=config)
```

## When A Limit Is Exceeded

Each enforced limit raises its own error. The three errors derive from `ContractError` and carry
`limit_name`, `limit_value` and `actual_value`.

| Error                          | Raised                                                                                       | Module                                                                                                                 |
| ------------------------------ | -------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `ResolutionDepthExceededError` | By the resolve whose chain exceeds `max_resolution_depth`; `resolution_path` holds the chain | [`exceptions/runtime/depth.py`](../../../packages/di-effect-core/src/di_effect_core/exceptions/runtime/depth.py)       |
| `GraphSizeExceededError`       | By the registration that adds a dependency edge that takes the graph past `max_graph_size`   | [`exceptions/runtime/capacity.py`](../../../packages/di-effect-core/src/di_effect_core/exceptions/runtime/capacity.py) |
| `CacheSizeExceededError`       | By the resolve that would create one singleton more than `max_singletons`                    | [`exceptions/runtime/capacity.py`](../../../packages/di-effect-core/src/di_effect_core/exceptions/runtime/capacity.py) |

```python
from di_effect_core.exceptions.runtime.depth import ResolutionDepthExceededError
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject


class Storage:
    pass


class Repository:
    def __init__(self, storage: Inject[Storage]) -> None:
        self.storage = storage


class Service:
    def __init__(self, repository: Inject[Repository]) -> None:
        self.repository = repository


injector = Injector(config=DIConfig(limits=ResourceLimits(max_resolution_depth=2)))
injector.register(Storage)
injector.register(Repository)
injector.register(Service)

try:
    injector.resolve(Service)
except ResolutionDepthExceededError as exc:
    assert (exc.limit_name, exc.limit_value, exc.actual_value) == (
        "max_resolution_depth",
        2,
        3,
    )
    assert len(exc.resolution_path) == 3
```

### Resolution Depth

- Read `resolution_path` on the error to see the chain.
- Raise the limit when the chain is legitimate.
- Mark a dependency `Lazy`: it resolves on first use, in a resolve of its own, so it does not add to
  the depth of the resolve that created its owner.

### Graph Size

- The graph holds the keys that take part in a dependency edge. A registration without dependencies
  that nothing depends on is not counted. `injector.dependency_graph.get_statistics().node_count`
  gives the current size.
- Raise the limit, or split the registrations between several injectors: each injector has its own
  graph.

### Singleton Count

- Only singleton instances count. A transient instance and an instance of a request or session scope
  do not.
- Raise the limit, or give a dependency that lives for one request the scope `Scope.REQUEST`.

### Timeouts

`resolution_timeout_ms` and `factory_timeout_ms` bound nothing today: a factory that runs longer
than `factory_timeout_ms` still completes. `ResolutionTimeoutError` and `FactoryTimeoutError` are
defined in
[`exceptions/runtime/timeouts.py`](../../../packages/di-effect-core/src/di_effect_core/exceptions/runtime/timeouts.py),
and no package module raises them. To bound an async callable, wrap it with `with_timeout(seconds)`
from
[`runtime/resilience.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience.py);
it raises the built-in `TimeoutError`.

## Watching Usage

`Injector.resolve_with_metrics()` returns the instance and a `ResolutionMetrics` object with the
depth of that resolve, the graph size, the singleton count and the cache pressure, which is the
singleton count divided by `max_singletons`.

```python
import logging

from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)


class Storage:
    pass


class Service:
    def __init__(self, storage: Inject[Storage]) -> None:
        self.storage = storage


config = DIConfig(limits=ResourceLimits(max_resolution_depth=150, max_singletons=20000))
injector = Injector(config=config)
injector.register(Storage)
injector.register(Service)

instance, metrics = injector.resolve_with_metrics(Service)

logger.info(
    "Resolution depth: %s/%s",
    metrics.max_stack_depth,
    config.limits.max_resolution_depth,
)
logger.info("Graph size: %s/%s", metrics.graph_size, config.limits.max_graph_size)
logger.info("Singletons: %s/%s", metrics.singleton_count, metrics.max_singletons)
logger.info("Cache pressure: %.2f%%", metrics.cache_pressure * 100)
assert (metrics.max_stack_depth, metrics.graph_size, metrics.singleton_count) == (2, 2, 2)
```

## See Also

- [Performance Troubleshooting Guide](troubleshooting.md)
- [Benchmark Guide](benchmarks.md)
