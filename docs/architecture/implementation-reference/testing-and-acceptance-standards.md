# Testing and Acceptance Standards

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Implementation Reference](../implementation-reference.md)
- **Back**: [Implementation Reference](../implementation-reference.md)
- **Document Series**: 03 Implementation Guide (Part 5/5)
- **Previous**: [Hooks and Plugin System](hooks-and-plugin-system.md)
- **Next**: [Compilation Optimization and Caching](../lifecycle-and-diagnostics.md#compilation-optimization-and-caching)
- **Reading Time**: 30 minutes

## Document Notes

This document is the final part of the 03 series and focuses on **testing and quality assurance**:

- **Failure scenario testing**: P1-5 priority, covering factory exceptions, concurrent failures, and
  async cancellations
- **Completeness checks**: ADR coverage, code statistics, type checking

______________________________________________________________________

## Table of Contents

1. [Test suite overview](#test-suite-overview)
1. [P1-5: failure scenario tests](#failure-scenario-tests-p1-5)
1. [Completeness checks](#completeness-checks)

______________________________________________________________________

## Test suite overview

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Tests["tests/"]
  Tests --> Unit["unit/"]
  Unit --> UnitCore["di_effect_core"]
  Tests --> Integration["integration/"]
  Integration --> IntCore["di_effect_core"]
  Tests --> Property["property/"]
  Property --> PropCore["di_effect_core"]
```

Coverage targets: Line >=95%, Branch >=90% Critical paths: 100% Failure path coverage: >80% (P1-5
requirement)

**App-layer note**: Use a shared `build_test_injector()` harness pack with explicit overrides to
keep tests small and deterministic (see
[Application-Layer Minimization Patterns - SSOT](../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot)
and [Core Code Examples - Application Patterns](../../guides/usage/application-patterns.md)).

**Injector state note**: There is no implicit global injector. Use a fresh Injector per test (or a
fixture-scoped injector) to avoid cross-test leakage.

______________________________________________________________________

## Failure Scenario Tests (P1-5)

- **Problem**: The original design only covered success paths, not failures.
- **Priority**: P1 - important (production stability)
- **Effort**: 3 days

### test_factory_failures.py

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
    call_count = {"count": 0}

    def failing_factory() -> Any:
        call_count["count"] += 1
        if call_count["count"] == 1:
            raise ValueError("First call fails")
        return "Success"

    injector.register(str, failing_factory, scope=Scope.SINGLETON)

    # First call should raise
    with pytest.raises(ValueError, match="First call fails"):
        injector.resolve(str)

    # Second call should retry and succeed
    result = injector.resolve(str)
    assert result == "Success"
    assert call_count["count"] == 2  # verify retry


def test_transient_factory_exception_propagation() -> Any:
    """Transient factory exceptions should propagate directly."""
    injector = Injector()

    def failing_factory() -> Any:
        raise RuntimeError("Always fails")

    injector.register(str, failing_factory, scope=Scope.TRANSIENT)

    # Every call should raise
    with pytest.raises(RuntimeError, match="Always fails"):
        injector.resolve(str)

    with pytest.raises(RuntimeError, match="Always fails"):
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

    assert "C -> B -> A" in str(exc_info.value)
```

### test_concurrent_failures.py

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
    barrier = threading.Barrier(10)  # 10 threads sync
    results = {}
    errors = {}
    lock = threading.Lock()

    def slow_factory() -> Any:
        barrier.wait()  # start together
        time.sleep(0.01)
        # Only thread 1 fails
        if threading.current_thread().name == "Thread-1":
            raise ValueError("Thread-1 fails")
        return "Success"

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
    assert len(errors) >= 1  # Thread-1 should fail
    assert len(results) >= 9  # others succeed
    assert all(v == "Success" for v in results.values())


def test_thread_safe_injector_exception_cleanup() -> Any:
    """ThreadSafeInjector should release locks after exceptions."""
    injector = ThreadSafeInjector()

    def failing_factory() -> Any:
        raise RuntimeError("Factory fails")

    injector.register(str, failing_factory, scope=Scope.SINGLETON)

    # First call fails
    with pytest.raises(RuntimeError):
        injector.resolve(str)

    # Verify lock released: second call should not deadlock
    start = time.time()
    with pytest.raises(RuntimeError):
        injector.resolve(str)
    duration = time.time() - start

    assert duration < 0.1, "Lock should be released immediately"
```

### test_async_cancellation.py

**Goal**: Validate cleanup when AsyncInjector cancellation occurs.

```python
from typing import Any
import asyncio

import pytest

from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.keys.core import NameKey
from di_effect_core.registry.scope import Scope


def create_task_compat(coro):
    if hasattr(asyncio, "create_task"):
        return asyncio.create_task(coro)
    return asyncio.ensure_future(coro)


@pytest.mark.asyncio
async def test_async_cancellation_cleanup() -> Any:
    """Cancelling async resolve should clean up pending tasks."""
    async_injector = AsyncInjector()
    cleanup_called = []

    async def slow_factory() -> Any:
        try:
            await asyncio.sleep(10)  # long sleep
            return "Never reached"
        finally:
            cleanup_called.append(True)

    async_injector.register(str, slow_factory, scope=Scope.SINGLETON)

    # Start resolve and cancel
    task = create_task_compat(async_injector.resolve(str))
    await asyncio.sleep(0.01)  # let factory start
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

    # Verify cleanup
    await asyncio.sleep(0.1)  # wait for finally
    assert cleanup_called, "Factory cleanup should be called"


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
        return Resource("A")

    async def resource_b_factory() -> Any:
        await asyncio.sleep(0.01)
        raise ValueError("B failed")

    async def resource_c_factory() -> Any:
        return Resource("C")

    resource_a = NameKey("resource.A")
    resource_b = NameKey("resource.B")
    resource_c = NameKey("resource.C")

    async_injector.register(resource_a, resource_a_factory)
    async_injector.register(resource_b, resource_b_factory)
    async_injector.register(resource_c, resource_c_factory)

    # Concurrent resolve should fail
    with pytest.raises(ValueError, match="B failed"):
        await asyncio.gather(
            async_injector.resolve(resource_a),
            async_injector.resolve(resource_b),
            async_injector.resolve(resource_c),
        )

    # Verify rollback: created resources should be cleaned up
    await asyncio.sleep(0.1)
    assert created_instances
    assert destroyed_instances, "Created resources should be cleaned up"
```

### Acceptance criteria

**P1-5 completion**:

- 3 test files implemented (around 25 test cases)
- Failure path coverage >80%
- All negative tests pass
- Documentation updated

______________________________________________________________________

## Completeness checks

### ADR implementation checklist

| ADR | Decision                      | Location                                                                                                                                                                                                |
| --- | ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 001 | Immutability                  | di_effect_compat.attrs.frozen + collections/pmap.py (result/, graph/)                                                                                                                                   |
| 002 | Five-layer architecture       | result/ + runtime/effect.py + computation/core.py + registry/ + injector/                                                                                                                               |
| 004 | Injector.run() returns Result | injector/core.py                                                                                                                                                                                        |
| 005 | Scope abstraction             | scope/manager.py + scope/state.py                                                                                                                                                                       |
| 007 | Exception system              | exceptions/ (base.py + subclasses)                                                                                                                                                                      |
| 008 | Backports integration         | computation/core.py, injector/asyncio.py                                                                                                                                                                |
| 010 | AsyncInjector                 | injector/asyncio.py (asyncio.gather)                                                                                                                                                                    |
| 012 | ThreadSafeInjector            | injector/threading.py (Scope writes locked)                                                                                                                                                             |
| 013 | Progressive compilation       | compiler/core.py + injector/plan_ops                                                                                                                                                                    |
| 015 | OpenTelemetry plugin          | hooks/core.py + [packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py](../../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py) |
| 018 | Graph export + visualization  | graph/core.py (Mermaid/JSON/stats)                                                                                                                                                                      |
| 023 | Result type definition        | result/base.py                                                                                                                                                                                          |
| B-3 | Lazy[T] cycle breaking        | runtime/lazy.py (lazy-object-proxy)                                                                                                                                                                     |

### Code statistics

Key module entrypoints:

- [`runtime/effect.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/effect.py)
- [`computation/core.py`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py)
- [`runtime/lazy.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/lazy.py)
- [`plugins/opentelemetry.py`](../../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py)

```text
Module Path Purpose
exceptions/ Error taxonomy + context
result/ Result base + combinators
runtime/effect.py Effect composition
computation/core.py Computation metadata
graph/ Graph analysis + export
registry/ Registry + versioning
injector/ Core injector + thread/async variants
scope/ Scope manager + helpers
runtime/lazy.py Lazy[T] resolution
hooks/ Hook system (Pluggy)
packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py OpenTelemetry integration (extension-only)
Line counts are tracked via `python -m scripts.checks.check_doc_metrics`.
```

### Type checking

Canonical type gate: [RUN-90](../../guides/reference/runbook-registry.md) via
[`scripts/run/run_mypy.py`](../../../scripts/run/run_mypy.py).

```bash
RUN-90


## Expected: 0 errors
```

______________________________________________________________________

## Next Steps

Read [Compilation Optimization and Caching](../lifecycle-and-diagnostics.md#compilation-optimization-and-caching) for:

- Progressive compilation (ADR-013)
- Global cache (ADR-016)
- Constructor injection (ADR-006)
- Lazy[T] cycle handling
- Lifecycle protocols (****post_init****, ****pre_destroy****)
- Detailed error diagnostics
