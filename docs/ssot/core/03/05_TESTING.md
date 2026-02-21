# 03.05 - Testing and Acceptance Standards

- **Document Series**: 03 Implementation Guide (Part 5/5)
- **Previous**: [../03/04_HOOKS_PLUGINS.md](../03/04_HOOKS_PLUGINS.md)
- **Next**: [../04/01_COMPILATION_CACHE.md](../04/01_COMPILATION_CACHE.md)
- **Reading Time**: 30 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-12
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Document Notes

This document is the final part of the 03 series and focuses on **testing and quality assurance**:

- **Failure scenario testing**: P1-5 priority, covering factory exceptions, concurrent failures, and async cancellations
- **Completeness checks**: ADR coverage, code statistics, type checking

______________________________________________________________________

## Table of Contents

1. [Test suite overview](#1-test-suite-overview)
1. [P1-5: failure scenario tests](#2-p1-5-failure-scenario-tests)
1. [Completeness checks](#3-completeness-checks)

______________________________________________________________________

## 1. Test suite overview

```text
tests/
|-- unit/di_effect_core/ # core DI unit coverage
|-- integration/di_effect_core/ # DI flow + async flow integration
+-- property/di_effect_core/ # opt-in property tests

Coverage targets: Line >=95%, Branch >=90%
Critical paths: 100%
Failure path coverage: >80% (P1-5 requirement)
```

**App-layer note**: Use a shared `build_test_injector()` harness pack with explicit overrides to keep tests small and deterministic (see guides/usage/03_ENTERPRISE_POSITIONING.md Section 9 and guides/usage/01_CODE_EXAMPLES.md Section 11).

**Global injector note**: If you rely on the default `di` injector, call `di.reset()` between tests to avoid cross-test leakage.

______________________________________________________________________

## 2. P1-5: failure scenario tests

- **Problem**: The original design only covered success paths, not failures.
- **Priority**: P1 - important (production stability)
- **Effort**: 3 days

### 2.1 test_factory_failures.py

**Goal**: Validate behavior when factories raise exceptions.

```python
from typing import Any
import pytest

from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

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

    @injector.register
    class B:
        def __init__(self, a: Inject[A]) -> None:
            self.a = a

    @injector.register
    class C:
        def __init__(self, b: Inject[B]) -> None:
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

from di_effect_core.injector.threading import ThreadSafeInjector
from di_effect_core.registry.scope import Scope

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

from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.registry.scope import Scope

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

______________________________________________________________________

## 3. Completeness checks

### 4.1 ADR implementation checklist

| ADR | Decision                      | Location                                                              |
| --- | ----------------------------- | --------------------------------------------------------------------- |
| 001 | Immutability                  | di_effect_compat.attrs.frozen + pyrsistent (result/core.py, graph.py) |
| 002 | Five-layer architecture       | result/effect/computation/registry/injector                           |
| 004 | Injector.run() returns Result | injector.py                                                           |
| 005 | Scope abstraction             | scope.py (ScopeManager + contextvars)                                 |
| 007 | Exception system              | exceptions.py (Error + subclasses)                                    |
| 008 | Backports integration         | computation.py, injector/asyncio.py                                   |
| 010 | AsyncInjector                 | injector/asyncio.py (asyncio.gather)                                  |
| 012 | ThreadSafeInjector            | injector/threading.py (Scope writes locked)                           |
| 013 | Progressive compilation       | compiler.py, injector.py                                              |
| 015 | OpenTelemetry plugin          | hooks.py + di-effect-observability (extension-only)                   |
| 018 | Graph export + visualization  | graph.py (Mermaid/JSON/stats; ADR-019 superseded)                     |
| 023 | Result type definition        | result/core.py                                                        |
| B-3 | Lazy[T] cycle breaking        | lazy.py (lazy-object-proxy)                                           |

### 4.2 Code statistics

```text
Module Lines Purpose
______________________________________________________________________
exceptions.py ~120 Exception system (spellcheck + cycle detection)
result/core.py ~90 Result[E, T] monad
effect.py ~50 Effect[R, E, T] monad (Layer 1)
computation.py ~100 Computation[R, E, T] (Layer 2)
graph.py ~150 Dependency graph + Mermaid/JSON + stats
registry.py ~130 Registry + versioning (ADR-013)
injector.py ~80 Base injector
injector/threading.py ~40 Thread-safe injector (Scope writes locked)
injector/asyncio.py ~100 Async injector (asyncio.gather)
scope.py ~100 Scope management (contextvars)
lazy.py ~70 Lazy[T] resolution
hooks.py ~130 Hook system (Pluggy)
di-effect-observability/plugins/opentelemetry.py ~220 OpenTelemetry integration (extension-only)
______________________________________________________________________
Total ~1380 Core implementation (13 modules)
```

### 4.3 Type checking

```bash
RUN-90
# Expected: 0 errors
```

______________________________________________________________________

## Next Steps

Read [../04/01_COMPILATION_CACHE.md](../04/01_COMPILATION_CACHE.md) for:

- Progressive compilation (ADR-013)
- Global cache (ADR-016)
- Constructor injection (ADR-006)
- Lazy[T] cycle handling
- Lifecycle protocols (**__post_init__**, **__pre_destroy__**)
- Detailed error diagnostics
