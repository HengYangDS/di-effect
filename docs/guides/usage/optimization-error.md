# Core Code Examples - Optimization & Error Handling

- **Document version**: 2.0
- **Last Updated**: 2026-03-01
- **Purpose**: Performance optimization, error handling, and visualization examples
- **Status**: Active
- **Reference map**: [Usage Guides Index](README.md)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

## Document Navigation

- **Previous**: [Advanced Features](advanced-features.md)
- **Next**: [Conventions & Types](conventions-types.md)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

______________________________________________________________________

## Performance Optimization Examples

### Progressive Compilation

- **Example ID**: `PERF-COMPILE-001`
- **Document references**: [Compilation Optimization and Caching](../../architecture/lifecycle-and-diagnostics.md#compilation-optimization-and-caching),
  [ADR-013](../../adr/accepted/adr-013-progressive-compilation.md)

```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

injector = Injector(auto_compile=True, compile_threshold=0)


# Pre-compile dependency graph
@injector.register
class ServiceA:
    pass


@injector.register
class ServiceB:
    pass


@di.injectable
def handler(a: Inject[ServiceA], b: Inject[ServiceB]) -> Result[Exception, str]:
    return Result.success("success")


# First run: compile + execute (cold)
result1 = injector.run(handler)

# Subsequent runs: execute only (plan reuse)
result2 = injector.run(handler)
result3 = injector.run(handler)

# Check compilation status (plan cache stats)
stats = injector.plan_cache_stats()
# stats include hits/misses/evictions for validation
```

**Performance targets**: see
[`guides/perf/benchmarks.md`](../perf/benchmarks.md) (numbers are workload-dependent).

### Signature Cache

- **Example ID**: `PERF-CACHE-001`
- **Document references**: [Compilation Optimization and Caching](../../architecture/lifecycle-and-diagnostics.md#compilation-optimization-and-caching)

```python
from typing import Any
import inspect

from di_effect_compat.cache import cache
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Param
from di_effect_core.result.base import Result


@di.injectable
def expensive_signature_function(
    a: Param[int],
    b: Param[str],
    c: Param[float],
    d: Param[list],
    e: Param[dict],
) -> Result[Exception, tuple]:
    return Result.success((a, b, c, d, e))


@cache
def _cached_signature(fn: Any) -> Any:
    return inspect.signature(fn)


# First call: parse signature (uncached)
sig1 = inspect.signature(expensive_signature_function)

# Subsequent calls: cached
sig2 = _cached_signature(expensive_signature_function)
sig3 = _cached_signature(expensive_signature_function)

# Target speedup: see guides/perf/benchmarks.md
```

______________________________________________________________________

## Error Handling Examples

### Dependency Not Found

- **Example ID**: `ERROR-DEP-001`
- **Document references**: [Examples and FAQ](../../architecture/framework-overview.md#examples-and-faq)

```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class UndefinedService:
    pass


injector = Injector()


@di.injectable
def handler(missing_service: Inject[UndefinedService]) -> Result[Exception, str]:
    return Result.success("unreachable")


try:
    injector.run(handler)
except DependencyNotFoundError as e:
    error_text = str(e)
    # Output:
    # Dependency not found: UndefinedService
    # Required by: handler (function at line 123)
    #
    # Suggestion: Did you forget @di.register on UndefinedService?
```

**Enhanced diagnostics** (ADR-007):

- Explicitly names the missing dependency
- Shows the call chain (who requires it)
- Provides fix suggestions

### Circular Dependency Error

- **Example ID**: `ERROR-CYCLE-001`
- **Document references**: [Lifecycle and Diagnostics](../../architecture/lifecycle-and-diagnostics.md)

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

injector = Injector()


# Error: direct cycle (no Lazy)
@injector.register
class A:
    def __init__(self, b: Inject["B"]) -> None:  # Should use Lazy[Inject['B']]
        self.b = b


@injector.register
class B:
    def __init__(self, a: Inject["A"]) -> None:  # Should use Lazy[Inject['A']]
        self.a = a


@di.injectable
def handler(a: Inject[A]) -> Result[Exception, A]:
    return Result.success(a)


try:
    injector.run(handler)
except DependencyCycleError as e:
    error_text = str(e)
    # Output:
    # Circular dependency detected:
    # A -> B -> A
    #
    # Fix: Use Lazy[T] for at least one dependency:
    # class A:
    #     def __init__(self, b: Lazy[Inject['B']]) -> None:
    #         self._b = b
```

______________________________________________________________________

## Visualization Examples

### Dependency Graph Export

- **Example ID**: `VIZ-GRAPH-001`
- **Document references**: [Dependency Injection System Implementation](../../architecture/implementation-reference/dependency-injection-system-implementation.md),
  [ADR-018](../../adr/accepted/adr-018-graph-persistence.md)

```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

injector = Injector()


@injector.register
class Database:
    pass


@injector.register
class Cache:
    pass


@injector.register
class UserService:
    def __init__(self, db: Inject[Database], cache: Inject[Cache]) -> None:
        self.db = db
        self.cache = cache


@di.injectable
def handler(service: Inject[UserService]) -> Result[Exception, str]:
    return Result.success("success")


# Run once to build the dependency graph
injector.run(handler)

# Export Mermaid graph
mermaid = injector.dependency_graph.to_mermaid()
# mermaid contains the Mermaid DSL string
# Output:
# graph TD
# handler --> UserService
# UserService --> Database
# UserService --> Cache
```

______________________________________________________________________

## Document Navigation (continued)

- **Previous**: [Advanced Features](advanced-features.md)
- **Next**: [Conventions & Types](conventions-types.md)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

______________________________________________________________________

## Example ID Index

This module contains the following Example IDs:

- `PERF-COMPILE-001`: Progressive Compilation
- `PERF-CACHE-001`: Signature Cache
- `ERROR-DEP-001`: Dependency Not Found
- `ERROR-CYCLE-001`: Circular Dependency Error
- `VIZ-GRAPH-001`: Dependency Graph Export

______________________________________________________________________

## Version History

| Version | Date       | Changes                                                              |
| ------- | ---------- | -------------------------------------------------------------------- |
| 2.0     | 2026-02-20 | Split from main CODE_EXAMPLES.md; improved formatting and navigation |
| 1.5     | 2026-02-01 | Original content from unified CODE_EXAMPLES.md                       |

______________________________________________________________________

## Maintenance

**Document owner**: DI+Effect framework team **Review cadence**: Required before every release
