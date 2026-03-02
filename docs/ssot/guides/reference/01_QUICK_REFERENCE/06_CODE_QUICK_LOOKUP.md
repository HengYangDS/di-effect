# Code Quick Lookup

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](../01_QUICK_REFERENCE.md)

## Exception Handling

```python
# ADR-007: inherit from Error
from di_effect_core.injector.core import Injector
from di_effect_core.exceptions.base import Error
from di_effect_core.exceptions.missing import DependencyNotFoundError


class Database:
    pass


injector = Injector()

try:
    injector.resolve(Database)  # typo
except DependencyNotFoundError as e:
    assert isinstance(e, Error)
    suggestions = e.suggestions  # ['Databasee']
```

### Performance Optimization

```python
# ADR-008: backports
from typing import Any
import inspect
from di_effect_compat.cache import cache, cached_property


@cache  # target: see BENCHMARK_SPEC
def _cached_signature(fn: Any) -> Any:
    return inspect.signature(fn)


def analyze(fn: Any) -> Any:
    return _cached_signature(fn)


class Computation:
    @cached_property  # lazy
    def dep(self) -> Any:
        return analyze(self._fn)
```

### Registry Utilities

```python
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.registry import RegistryBuilder, Scope

builder = RegistryBuilder()
builder.register(TypeKey(Databasee), lambda: Databasee(), scope=Scope.SINGLETON)
registry = builder.freeze()  # prevent further mutation
```

### Diagnostics and Plan Cache

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector

config = DIConfig(plan_cache_policy="compatible", plan_cache_auto_prune=True)
injector = Injector(config=config)
stats = injector.plan_cache_stats()
pruned = injector.plan_cache_prune()
injector.plan_cache_clear()
snapshot = injector.diagnostics()
plan_snapshot = injector.plan_cache_snapshot()
```

```text
di-effect doctor graph --factory module:build_injector
di-effect doctor graph --mermaid -
di-effect doctor graph --graph-json var/artifacts/graph.json --strong-only
di-effect doctor graph --edges-summary
di-effect doctor plan
di-effect doctor plan --json
di-effect doctor plan --check
di-effect doctor plan --prune
di-effect doctor plan --prune-strict
di-effect doctor plan --filter incompatible
di-effect doctor plan --export var/artifacts/plan_cache.json
di-effect doctor plan --import var/artifacts/plan_cache.json
```

### Dependency Annotation Validation

```python
from di_effect_core.computation.core import Computation
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


class Repo:
    pass


def handler(repo: Inject[Repo], limit: Param[int], missing) -> Result[Exception, str]:
    _ = missing
    return Result.success("ok")


report = Computation.from_function(handler, strict=False).validate_dependencies()
assert report.ok is False
```

### Circular Dependencies

```python
# B-3: Lazy[T]
from typing import Any
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


class OrderService:
    def find_by_user(self, user_id: int) -> Any:
        return []


class UserService:
    def __init__(self, order_service: Lazy[Inject["OrderService"]]) -> None:
        self.order_service = order_service  # deferred resolution

    def get_orders(self, user_id: Any) -> Any:
        return self.order_service.get().find_by_user(user_id)
```

### Lifecycle

```python
# B-5: Lifecycle hooks
from typing import Any


def create_connection(*_args: Any, **_kwargs: Any) -> Any:
    class _Conn:
        def __init__(self) -> None:
            self.closed = False

        def close(self) -> Any:
            self.closed = True

    return _Conn()


class Databasee:
    def __post_init__(self) -> Any:
        """Called after injection."""
        self.conn = create_connection("postgres://")

    def __pre_destroy__(self) -> Any:
        """Cleanup before disposal."""
        self.conn.close()
```

### Visualization

```python
from di_effect_core.injector.core import Injector


class TextFormatter:
    def format(self, stats) -> str:
        return (
            "Dependency Graph Statistics:\n"
            f"Nodes: {stats.node_count}\n"
            f"Edges: {stats.edge_count}\n"
            f"DAG: {stats.is_dag}"
        )


injector = Injector()

# ADR-018: Mermaid/JSON
mermaid = injector.dependency_graph.to_mermaid(include_lazy=False)
graph_json = injector.dependency_graph.to_json(include_lazy=True)

# ADR-018: Graph statistics (Return, Don't Print)
stats = injector.dependency_graph.get_statistics()
# User-side formatting/output (core returns data only)
formatted = TextFormatter().format(stats)
```

### Monitoring

```python
# ADR-015: OpenTelemetry (extension-only)
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

plugin = OpenTelemetryPlugin(service_name="my-app")
get_global_hooks().register(plugin)
# -> automatic dependency resolution tracing
```
