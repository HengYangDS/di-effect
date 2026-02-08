# 03.05 - Testing and Acceptance Standards

- **Document Series**: 03 Implementation Guide (Part 5/5)
- **Previous**: [../03/04_HOOKS_PLUGINS.md](../03/04_HOOKS_PLUGINS.md)
- **Next**: [../04/01_COMPILATION_CACHE.md](../04/01_COMPILATION_CACHE.md)
- **Reading Time**: 30 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-08
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Document Notes

This document is the final part of the 03 series and focuses on **testing and quality assurance**:

- **Failure scenario testing**: P1-5 priority, covering factory exceptions, concurrent failures, and async cancellations
- **Performance benchmarks**: P1-6 priority, validating targets in `guides/perf/01_BENCHMARK_SPEC.md`
- **Completeness checks**: ADR coverage, code statistics, type checking

---

## Table of Contents

1. [Test suite overview](#1-test-suite-overview)
2. [P1-5: failure scenario tests](#2-p1-5-failure-scenario-tests)
3. [P1-6: performance benchmarks](#3-p1-6-performance-benchmarks)
4. [Completeness checks](#4-completeness-checks)

---

## 1. Test suite overview

```text
tests/di_effect_core/
|-- unit/ # Unit tests
| |-- test_exceptions.py # exception inheritance, spelling suggestions, cycle detection
| |-- test_result.py # Monad laws (3 laws)
| |-- test_effect.py # flat_map semantics, Monad laws
| |-- test_computation.py # dependency analysis, cached_property
| |-- test_graph.py # Mermaid/JSON export, stats, cycle detection
| |-- test_registry.py # versioning, override checks, snapshots
| |-- test_injector.py # resolve logic, Scope, exceptions
| |-- test_scope.py # nested scopes, contextvars, cleanup
| |-- test_lazy.py # lazy resolution, cycles, proxy
| +-- test_hooks.py # Pluggy integration, hook triggers
|-- integration/ # Integration tests
| |-- test_di_flow.py # full DI flow
| |-- test_async_flow.py # async DI flow
| |-- test_compilation.py # progressive compilation (see 04 docs)
| +-- test_lifecycle.py # lifecycle hooks (see 04 docs)
|-- concurrency/ # Concurrency tests
| |-- test_thread_safety.py # Scope writes locked, 100-thread concurrency
| |-- test_async_concurrency.py # asyncio.gather, 10 dependency concurrency
| +-- test_race_conditions.py # race condition detection
|-- advanced/ # Advanced feature tests
| |-- test_circular_dependencies.py # Lazy breaks cycles
| |-- test_error_diagnosis.py # error diagnosis, spelling suggestions
| +-- test_performance.py # performance benchmarks
|-- failure_scenarios/ # P1-5: failure scenario tests (negative tests)
| |-- test_factory_failures.py # factory exception behavior
| |-- test_concurrent_failures.py # concurrent resolve failure behavior
| +-- test_async_cancellation.py # AsyncInjector cancellation cleanup
+-- examples/ # Example tests
|-- test_basic_usage.py # basic usage
+-- test_async_usage.py # async usage

Coverage targets: Line >=95%, Branch >=90%
Critical paths: 100%
Failure path coverage: >80% (P1-5 requirement)
```

**App-layer note**: Use a shared `build_test_injector()` harness pack with explicit overrides to keep tests small and deterministic (see guides/usage/03_ENTERPRISE_POSITIONING.md Section 9 and guides/usage/01_CODE_EXAMPLES.md Section 11).

---

## 2. P1-5: failure scenario tests

- **Problem**: The original design only covered success paths, not failures.
- **Priority**: P1 - important (production stability)
- **Effort**: 3 days
### 2.1 test_factory_failures.py

**Goal**: Validate behavior when factories raise exceptions.

```python
from typing import Any
import pytest

from di_effect_core.di import di
from di_effect_core.exceptions import DependencyNotFoundError
from di_effect_core.injector import Injector
from di_effect_core.scope import Scope

def test_factory_exception_during_singleton_creation() -> Any:
    """When a singleton factory raises, it should:
    1. Not cache the exception instance
    2. Retry on next call
    3. Propagate the exception to the caller
    """
    injector = Injector()
    call_count = {'count': 0}

    def failing_factory() -> Any:
        call_count['count'] += 1
        if call_count['count'] == 1:
            raise ValueError('First call fails')
        return 'Success'

    injector.register(str, failing_factory, scope=Scope.SINGLETON)

    # First call should raise
    with pytest.raises(ValueError, match='First call fails'):
        injector.resolve(str)

    # Second call should retry and succeed
    result = injector.resolve(str)
    assert result == 'Success'
    assert call_count['count'] == 2 # verify retry

def test_transient_factory_exception_propagation() -> Any:
    """Transient factory exceptions should propagate directly."""
    injector = Injector()

    def failing_factory() -> Any:
        raise RuntimeError('Always fails')

    injector.register(str, failing_factory, scope=Scope.TRANSIENT)

    # Every call should raise
    with pytest.raises(RuntimeError, match='Always fails'):
        injector.resolve(str)

    with pytest.raises(RuntimeError, match='Always fails'):
        injector.resolve(str)

def test_dependency_chain_failure_propagation() -> Any:
    """Missing dependency in a chain should surface with full path."""
    injector = Injector()

    class A:
        pass

    @di.register
    class B:
        def __init__(self, a: A) -> None:
            self.a = a

    @di.register
    class C:
        def __init__(self, b: B) -> None:
            self.b = b

    # Resolving C should show full dependency path: C -> B -> A (missing)
    with pytest.raises(DependencyNotFoundError) as exc_info:
        injector.resolve(C)

    assert 'C -> B -> A' in str(exc_info.value)
```

### 2.2 test_concurrent_failures.py

**Goal**: Validate thread behavior when concurrent resolves fail.

```python
from typing import Any
import threading
import time

import pytest

from di_effect_core.thread_safe_injector import ThreadSafeInjector
from di_effect_core.scope import Scope

def test_concurrent_resolve_with_one_failure() -> Any:
    """One thread failure should not affect other threads in singleton creation."""
    injector = ThreadSafeInjector()
    barrier = threading.Barrier(10) # 10 threads sync
    results = {}
    errors = {}
    lock = threading.Lock()

    def slow_factory() -> Any:
        barrier.wait() # start together
        time.sleep(0.01)
        # Only thread 1 fails
        if threading.current_thread().name == 'Thread-1':
            raise ValueError('Thread-1 fails')
        return 'Success'

    injector.register(str, slow_factory, scope=Scope.SINGLETON)

    def resolve_in_thread() -> Any:
        thread_name = threading.current_thread().name
        try:
            value = injector.resolve(str)
            with lock:
                results[thread_name] = value
        except ValueError as exc:
            with lock:
                errors[thread_name] = exc

    threads = [
        threading.Thread(target=resolve_in_thread, name=f"Thread-{i}")
        for i in range(1, 11)
    ]

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Verify results
    assert len(errors) >= 1 # Thread-1 should fail
    assert len(results) >= 9 # others succeed
    assert all(v == 'Success' for v in results.values())

def test_thread_safe_injector_exception_cleanup() -> Any:
    """ThreadSafeInjector should release locks after exceptions."""
    injector = ThreadSafeInjector()

    def failing_factory() -> Any:
        raise RuntimeError('Factory fails')

    injector.register(str, failing_factory, scope=Scope.SINGLETON)

    # First call fails
    with pytest.raises(RuntimeError):
        injector.resolve(str)

    # Verify lock released: second call should not deadlock
    start = time.time()
    with pytest.raises(RuntimeError):
        injector.resolve(str)
    duration = time.time() - start

    assert duration < 0.1, 'Lock should be released immediately'
```

### 2.3 test_async_cancellation.py

**Goal**: Validate cleanup when AsyncInjector cancellation occurs.

```python
from typing import Any
import asyncio

import pytest

from di_effect_core.async_injector import AsyncInjector
from di_effect_core.scope import Scope

def create_task_compat(coro):
    if hasattr(asyncio, 'create_task'):
        return asyncio.create_task(coro)
    return asyncio.ensure_future(coro)

@pytest.mark.asyncio
async def test_async_cancellation_cleanup() -> Any:
    """Cancelling async resolve should clean up pending tasks."""
    async_injector = AsyncInjector()
    cleanup_called = []

    async def slow_factory() -> Any:
        try:
            await asyncio.sleep(10) # long sleep
            return 'Never reached'
        finally:
            cleanup_called.append(True)

    async_injector.register(str, slow_factory, scope=Scope.SINGLETON)

    # Start resolve and cancel
    task = create_task_compat(async_injector.resolve(str))
    await asyncio.sleep(0.01) # let factory start
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

    # Verify cleanup
    await asyncio.sleep(0.1) # wait for finally
    assert cleanup_called, 'Factory cleanup should be called'

@pytest.mark.asyncio
async def test_async_partial_failure_rollback() -> Any:
    """Partial failures in async concurrent resolution should roll back created instances."""
    async_injector = AsyncInjector()
    created_instances = []
    destroyed_instances = []

    class Resource:
        def __init__(self, name: Any) -> None:
            self.name = name
            created_instances.append(name)

        async def __aenter__(self) -> Any:
            return self

        async def __aexit__(self, *args: Any) -> Any:
            destroyed_instances.append(self.name)

    async def resource_a_factory() -> Any:
        return Resource('A')

    async def resource_b_factory() -> Any:
        await asyncio.sleep(0.01)
        raise ValueError('B failed')

    async def resource_c_factory() -> Any:
        return Resource('C')

    async_injector.register(Resource, resource_a_factory, name='A')
    async_injector.register(Resource, resource_b_factory, name='B')
    async_injector.register(Resource, resource_c_factory, name='C')

    # Concurrent resolve should fail
    with pytest.raises(ValueError, match='B failed'):
        await asyncio.gather(
            async_injector.resolve(Resource, name='A'),
            async_injector.resolve(Resource, name='B'),
            async_injector.resolve(Resource, name='C'),
        )

    # Verify rollback: created resources should be cleaned up
    await asyncio.sleep(0.1)
    assert created_instances
    assert destroyed_instances, 'Created resources should be cleaned up'
```

### Acceptance criteria

**P1-5 completion**:

- 3 test files implemented (around 25 test cases)
- Failure path coverage >80%
- All negative tests pass
- Documentation updated

---

## 3. P1-6: performance benchmarks

- **Problem**: Performance targets are unverified; validate against `guides/perf/01_BENCHMARK_SPEC.md`.
- **Priority**: P1 - important (quality assurance)
- **Effort**: 2 days
### 3.1 Benchmark suite

Canonical benchmark runner: RUN-30 in [05_RUNBOOK_REGISTRY.md](../../guides/reference/05_RUNBOOK_REGISTRY.md) (writes `var/benchmarks/benchmark_results.json`).
Use `pytest-benchmark` for a smoke benchmark at `benchmarks/test_benchmark_smoke.py` to validate the harness.
Smoke run: RUN-31 in [05_RUNBOOK_REGISTRY.md](../../guides/reference/05_RUNBOOK_REGISTRY.md) (uses `python -B` plus explicit `--benchmark-storage=var/benchmarks` for `-o addopts=` flows; `.benchmarks` normalized to `var/benchmarks`).

#### Dependency resolution benchmarks

```python
from typing import Any
from di_effect_core.injector import Injector

def bench_resolve_10_dependencies(benchmark: Any) -> Any:
    """Benchmark resolving a 10-dependency chain."""
    injector = Injector()

    # Build a 10-layer dependency chain
    class Dep0:
        pass

    class Dep1:
        def __init__(self, dep0: Dep0) -> None:
            self.dep0 = dep0

    class Dep2:
        def __init__(self, dep1: Dep1) -> None:
            self.dep1 = dep1

    class Dep3:
        def __init__(self, dep2: Dep2) -> None:
            self.dep2 = dep2

    class Dep4:
        def __init__(self, dep3: Dep3) -> None:
            self.dep3 = dep3

    class Dep5:
        def __init__(self, dep4: Dep4) -> None:
            self.dep4 = dep4

    class Dep6:
        def __init__(self, dep5: Dep5) -> None:
            self.dep5 = dep5

    class Dep7:
        def __init__(self, dep6: Dep6) -> None:
            self.dep6 = dep6

    class Dep8:
        def __init__(self, dep7: Dep7) -> None:
            self.dep7 = dep7

    class Dep9:
        def __init__(self, dep8: Dep8) -> None:
            self.dep8 = dep8

    injector.register(Dep0, lambda: Dep0())
    injector.register(Dep1, lambda: Dep1(injector.resolve(Dep0)))
    injector.register(Dep2, lambda: Dep2(injector.resolve(Dep1)))
    injector.register(Dep3, lambda: Dep3(injector.resolve(Dep2)))
    injector.register(Dep4, lambda: Dep4(injector.resolve(Dep3)))
    injector.register(Dep5, lambda: Dep5(injector.resolve(Dep4)))
    injector.register(Dep6, lambda: Dep6(injector.resolve(Dep5)))
    injector.register(Dep7, lambda: Dep7(injector.resolve(Dep6)))
    injector.register(Dep8, lambda: Dep8(injector.resolve(Dep7)))
    injector.register(Dep9, lambda: Dep9(injector.resolve(Dep8)))

    # Benchmark resolve
    result = benchmark(injector.resolve, Dep9)

    assert result is not None

def bench_resolve_wide_dependencies(benchmark: Any) -> Any:
    """Benchmark resolving 10 parallel dependencies."""
    injector = Injector()

    # Create 10 independent dependencies
    dependency_types = [type(f"Dep{i}", (), {}) for i in range(10)]

    class Service:
        def __init__(self, *args: Any) -> None:
            self.resolved_dependencies = args

    # Register all dependencies
    for dep_type in dependency_types:
        injector.register(dep_type, lambda d=dep_type: d())

    injector.register(
        Service,
        lambda: Service(*[injector.resolve(dep_type) for dep_type in dependency_types])
    )

    # Benchmark resolve
    result = benchmark(injector.resolve, Service)

    assert result is not None
    assert len(result.resolved_dependencies) == 10
```

#### Compilation speedup benchmark

```python
from typing import Any
import time

from di_effect_compat.patches import frozen
from di_effect_core.computation import Computation
from di_effect_core.injector import Injector
from di_effect_core.result.core import Result

def bench_compilation_vs_interpretation() -> Any:
    """Compare compiled vs interpreted execution performance."""
    @frozen(slots=True)
    class DIConfig:
        auto_compile: bool = False
        compile_threshold: int = 3

    # Interpreted
    di_interp = Injector(DIConfig(auto_compile=False))

    # Compiled
    di_comp = Injector(DIConfig(auto_compile=True, compile_threshold=0))

    class A:
        pass

    class B:
        pass

    class C:
        pass

    def handler(a: A, b: B, c: C) -> str:
        return 'result'

    comp: Computation[dict, Exception, str] = Computation.from_function(handler)

    def require_success(res: Result[Exception, str]) -> str:
        def raise_error(error: Exception) -> str:
            raise error
        return res.fold(raise_error, lambda value: value)

    # Register dependencies (same for both injectors)
    for di in [di_interp, di_comp]:
        di.register(A, lambda: A())
        di.register(B, lambda: B())
        di.register(C, lambda: C())

    # Warm compiled version
    require_success(di_comp.run(comp))

    iterations = 1000
    start = time.perf_counter()
    for _ in range(iterations):
        require_success(di_interp.run(comp))
    interp_time = time.perf_counter() - start

    start = time.perf_counter()
    for _ in range(iterations):
        require_success(di_comp.run(comp))
    comp_time = time.perf_counter() - start

    speedup = interp_time / comp_time

    # ADR-011: return a metrics object for validation
    @frozen
    class BenchmarkResult:
        test_name: str
        speedup: float
        baseline_ms: float
        optimized_ms: float
        iterations: int

    return BenchmarkResult(
        test_name='compilation_vs_interpretation',
        speedup=speedup,
        baseline_ms=interp_time * 1000,
        optimized_ms=comp_time * 1000,
        iterations=iterations
    )
```

#### Signature cache benchmark

```python
from typing import Any
import inspect
import time

from di_effect_compat.patches import frozen
from di_effect_core.computation import _cached_signature

def bench_signature_cache_vs_nocache() -> Any:
    """Compare cached vs uncached signature analysis."""
    def complex_function(
        a: int, b: str, c: float, d: bool, e: list,
        f: dict, g: tuple, h: set, i: frozenset, j: bytes
    ) -> str:
        return 'result'

    # No cache
    iterations = 10000
    start = time.perf_counter()
    for _ in range(iterations):
        inspect.signature(complex_function)
    nocache_time = time.perf_counter() - start

    # Cached
    start = time.perf_counter()
    for _ in range(iterations):
        _cached_signature(complex_function)
    cache_time = time.perf_counter() - start

    speedup = nocache_time / cache_time

    # ADR-011: return a metrics object
    @frozen
    class BenchmarkResult:
        test_name: str
        speedup: float
        baseline_ms: float
        optimized_ms: float
        iterations: int

    return BenchmarkResult(
        test_name='signature_cache_speedup',
        speedup=speedup,
        baseline_ms=nocache_time * 1000,
        optimized_ms=cache_time * 1000,
        iterations=iterations
    )
```

### 3.2 Test examples - ADR-011

Benchmark functions should return result objects, and test functions validate targets:

```python
# tests/benchmarks/test_performance.py
from typing import Any
from benchmarks.helpers import (
    bench_compilation_vs_interpretation,
    bench_signature_cache_speedup,
    load_benchmark_targets,
)

TARGET_SPEEDUP = load_benchmark_targets() # SSOT: guides/perf/01_BENCHMARK_SPEC.md

def test_compilation_speedup() -> Any:
    """Verify compilation speedup target (BENCHMARK_SPEC)."""
    result = bench_compilation_vs_interpretation()

    # Assert on data object, not stdout
    target = TARGET_SPEEDUP['compilation_vs_interpretation']
    assert result.speedup >= target, f"Compilation speedup {result.speedup:.2f}x below target {target:.2f}x"

def test_signature_cache_speedup() -> Any:
    """Verify signature cache speedup (BENCHMARK_SPEC)."""
    result = bench_signature_cache_speedup()

    target = TARGET_SPEEDUP['signature_cache_speedup']
    assert result.speedup >= target, f"Cache speedup {result.speedup:.2f}x below target {target:.2f}x"

def test_all_benchmarks_generate_report() -> Any:
    """Run all benchmarks and generate report."""
    results = [
        bench_compilation_vs_interpretation(),
        bench_signature_cache_speedup(),
    # add additional benchmarks as needed
    ]

    # Generate JSON report for CI
    import json
    import time

    report = {
        'timestamp': time.time(),
        'benchmarks': [
            {
                'name': r.test_name,
                'speedup': r.speedup,
                'baseline_ms': r.baseline_ms,
                'optimized_ms': r.optimized_ms,
            }
            for r in results
        ]
    }

    with open('var/benchmarks/benchmark_results.json', 'w') as f:
        json.dump(report, f, indent=2)

    # All benchmarks must meet targets
    for r in results:
        assert r.speedup >= TARGET_SPEEDUP[r.test_name], f"{r.test_name} failed: {r.speedup:.2f}x"
```

### 3.3 Performance targets

| Metric                         | Target                | Validation                          |
| ------------------------------ | --------------------- | ----------------------------------- |
| Compilation speedup            | BENCHMARK_SPEC target | bench_compilation_vs_interpretation |
| Signature cache speedup        | BENCHMARK_SPEC target | bench_signature_cache_vs_nocache    |
| ThreadSafe overhead            | slight                | bench_thread_safe_overhead          |
| Async concurrency speedup      | BENCHMARK_SPEC target | bench_async_gather_speedup          |
| 10-layer dependency resolution | baseline              | bench_resolve_10_dependencies       |
| 10 parallel dependencies       | baseline              | bench_resolve_wide_dependencies     |

### Acceptance criteria

**P1-6 completion**:
- Benchmark suite implemented (about 6 benchmarks)
- All performance targets achieved
- CI integration (run on every PR)
- Performance report generation (HTML format)
- Documentation updated

---

## 4. Completeness checks

### 4.1 ADR implementation checklist

| ADR | Decision                      | Location                                                              |
| --- | ----------------------------- | --------------------------------------------------------------------- |
| 001 | Immutability                  | di_effect_compat.patches.frozen + pyrsistent (result/core.py, graph.py) |
| 002 | Five-layer architecture       | result/effect/computation/registry/injector                           |
| 004 | Injector.run() returns Result | injector.py                                                           |
| 005 | Scope abstraction             | scope.py (ScopeManager + contextvars)                                 |
| 007 | Exception system              | exceptions.py (Error + subclasses)                                    |
| 008 | Backports integration         | computation.py, async_injector.py                                     |
| 010 | AsyncInjector                 | async_injector.py (asyncio.gather)                                    |
| 012 | ThreadSafeInjector            | thread_safe_injector.py (Scope writes locked)                         |
| 013 | Progressive compilation       | compiler.py, injector.py                                              |
| 015 | OpenTelemetry plugin          | hooks.py + di-effect-observability (extension-only)                   |
| 018 | Graph export + visualization  | graph.py (Mermaid/JSON/stats; ADR-019 superseded)                      |
| 023 | Result type definition        | result/core.py                                                        |
| B-3 | Lazy[T] cycle breaking        | lazy.py (lazy-object-proxy)                                           |

### 4.2 Code statistics

```text
Module Lines Purpose
--------------------------------------------------------
exceptions.py ~120 Exception system (spellcheck + cycle detection)
result/core.py ~90 Result[E, T] monad
effect.py ~50 Effect[R, E, T] monad (Layer 1)
computation.py ~100 Computation[R, E, T] (Layer 2)
graph.py ~150 Dependency graph + Mermaid/JSON + stats
registry.py ~130 Registry + versioning (ADR-013)
injector.py ~80 Base injector
thread_safe_injector.py ~40 Thread-safe injector (Scope writes locked)
async_injector.py ~100 Async injector (asyncio.gather)
scope.py ~100 Scope management (contextvars)
lazy.py ~70 Lazy[T] resolution
hooks.py ~130 Hook system (Pluggy)
di-effect-observability/plugins/opentelemetry.py ~220 OpenTelemetry integration (extension-only)
--------------------------------------------------------
Total ~1380 Core implementation (13 modules)
```

### 4.3 Type checking

```bash
RUN-90
# Expected: 0 errors
```

---

## Next Steps

Read [../04/01_COMPILATION_CACHE.md](../04/01_COMPILATION_CACHE.md) for:

- Progressive compilation (ADR-013)
- Global cache (ADR-016)
- Constructor injection (ADR-006)
- Lazy[T] cycle handling
- Lifecycle protocols (**__post_init__**, **__pre_destroy__**)
- Detailed error diagnostics
