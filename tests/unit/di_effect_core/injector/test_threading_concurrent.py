"""Comprehensive threading tests for concurrent resolution.

Responsibility: Validate thread safety under realistic and extreme concurrent loads.
Usage: Run as part of CI/CD pipeline to verify thread safety guarantees.
Boundary: Focuses on concurrency correctness, not performance checks.
"""

# ============================================================================
# Imports
# ============================================================================

import gc
import os
import sys
import threading
import time

import pytest

from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Private Helpers
# ============================================================================


class Service:
    """Simple service for concurrency testing."""

    def __init__(self) -> None:
        self.value = "ok"
        self.thread_id = threading.get_ident()


class CountingService:
    """Service that tracks instantiation count."""

    _count = 0
    _lock = threading.Lock()

    def __init__(self) -> None:
        with CountingService._lock:
            CountingService._count += 1
            self.instance_id = CountingService._count

    @classmethod
    def reset_count(cls) -> None:
        with cls._lock:
            cls._count = 0


class HeavyService:
    """Service with non-trivial initialization."""

    def __init__(self) -> None:
        # Simulate expensive initialization
        time.sleep(0.001)
        self.data = list(range(1000))


# ============================================================================
# Tests
# ============================================================================


def test_singleton_uniqueness_under_contention() -> None:
    """Verify singleton is created exactly once under high contention.

    Requirement: Double-checked locking must prevent multiple instantiations.
    """
    injector = ThreadSafeInjector()
    CountingService.reset_count()
    injector.register(CountingService, CountingService, scope=Scope.SINGLETON)

    results: list[CountingService] = []
    errors: list[Exception] = []

    def worker() -> None:
        try:
            svc = injector.resolve(CountingService)
            results.append(svc)
        except Exception as exc:
            errors.append(exc)

    # Simulate high contention: 100 threads resolving simultaneously
    threads = [threading.Thread(target=worker) for _ in range(100)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Verify no errors occurred
    assert len(errors) == 0, f"Resolution errors: {errors}"

    # Verify all resolved instances are the same object
    assert len(results) == 100
    assert all(svc is results[0] for svc in results), "Singleton uniqueness violated"

    # Verify factory was called exactly once
    assert CountingService._count == 1, f"Factory called {CountingService._count} times, expected 1"


def test_request_scope_isolation_across_threads() -> None:
    """Verify REQUEST scope instances are isolated per scope, not per thread.

    Requirement:Scope isolation must work correctly in multi-threaded environments.
    """
    injector = ThreadSafeInjector()
    injector.register(Service, Service, scope=Scope.REQUEST)

    results: list[tuple] = []

    def worker() -> None:
        with injector.scope():
            svc1 = injector.resolve(Service)
            svc2 = injector.resolve(Service)
            # Within same scope: should be same instance
            results.append((svc1, svc2, svc1 is svc2))

    threads = [threading.Thread(target=worker) for _ in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Verify all scopes had singleton behavior within scope
    assert len(results) == 50
    assert all(same for _, _, same in results), "REQUEST scope singleton violated"

    # Verify instances across scopes are different
    all_instances = [svc1 for svc1, _, _ in results]
    unique_instances = {id(svc) for svc in all_instances}
    assert len(unique_instances) == 50, "REQUEST scope isolation violated"


def test_session_scope_sharing_across_threads() -> None:
    """Verify SESSION scope instances are shared across threads within same session.

    Requirement:Session scope must be thread-safe for multi-threaded request handlers.
    """
    injector = ThreadSafeInjector()
    injector.register(Service, Service, scope=Scope.SESSION)

    results: list[Service] = []

    def worker(token: object) -> None:
        with injector.bind_session(token):
            svc = injector.resolve(Service)
            results.append(svc)

    with injector.session_scope() as token:
        threads = [threading.Thread(target=worker, args=(token,)) for _ in range(30)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    # Verify all threads got the same session-scoped instance
    assert len(results) == 30
    assert all(svc is results[0] for svc in results), "SESSION scope sharing violated"


def test_transient_scope_creates_new_instances() -> None:
    """Verify TRANSIENT scope creates new instance on every resolution.

    Requirement:Transient instances must be independent even under contention.
    """
    injector = ThreadSafeInjector()
    injector.register(Service, Service, scope=Scope.TRANSIENT)

    results: list[Service] = []

    def worker() -> None:
        for _ in range(10):
            svc = injector.resolve(Service)
            results.append(svc)

    threads = [threading.Thread(target=worker) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Verify all instances are unique
    assert len(results) == 200
    unique_instances = {id(svc) for svc in results}
    assert len(unique_instances) == 200, "TRANSIENT scope uniqueness violated"


def test_mixed_scope_correctness() -> None:
    """Verify different scopes work correctly when mixed in dependency graph.

    Requirement:Scope semantics must be preserved in complex graphs.
    """
    injector = ThreadSafeInjector()

    class SingletonService:
        pass

    class RequestService:
        def __init__(self, singleton: Inject[SingletonService]) -> None:
            self.singleton = singleton

    injector.register(SingletonService, SingletonService, scope=Scope.SINGLETON)
    injector.register(RequestService, scope=Scope.REQUEST)

    results: list[tuple] = []

    def worker() -> None:
        with injector.scope():
            req_svc = injector.resolve(RequestService)
            results.append((req_svc, req_svc.singleton))

    threads = [threading.Thread(target=worker) for _ in range(40)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Verify singleton is shared across all request scopes
    singleton_instances = [singleton for _, singleton in results]
    assert all(s is singleton_instances[0] for s in singleton_instances), (
        "Singleton sharing violated"
    )

    # Verify request instances are different
    request_instances = [req for req, _ in results]
    unique_requests = {id(r) for r in request_instances}
    assert len(unique_requests) == 40, "Request scope isolation violated"


def test_race_condition_in_lazy_initialization() -> None:
    """Verify no race condition in lazy singleton initialization.

    Requirement:Double-checked locking must be correct.
    """
    injector = ThreadSafeInjector()
    CountingService.reset_count()
    injector.register(CountingService, CountingService, scope=Scope.SINGLETON)

    # First resolution in single thread
    first = injector.resolve(CountingService)
    assert CountingService._count == 1

    # Concurrent resolutions should not trigger re-initialization
    results: list[CountingService] = []

    def worker() -> None:
        for _ in range(100):
            svc = injector.resolve(CountingService)
            results.append(svc)

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Verify factory was still called only once
    assert CountingService._count == 1, "Race condition detected in lazy initialization"
    assert all(svc is first for svc in results), "Singleton identity violated"


def test_no_deadlock_under_complex_dependency_graph() -> None:
    """Verify no deadlock occurs with complex dependency graphs.

    Requirement:Complex graphs should not cause deadlocks.
    """
    injector = ThreadSafeInjector()

    # Use simpler graph without circular lazy deps to avoid forward ref issues in Python 3.14
    from di_effect_core.markers.injection import Inject

    class DatabaseService:
        pass

    class CacheService:
        def __init__(self, db: Inject[DatabaseService]) -> None:
            self.db = db

    class APIService:
        def __init__(self, db: Inject[DatabaseService], cache: Inject[CacheService]) -> None:
            self.db = db
            self.cache = cache

    injector.register(DatabaseService)
    injector.register(CacheService)
    injector.register(APIService)

    results: list[APIService] = []
    errors: list[Exception] = []

    def worker() -> None:
        try:
            api = injector.resolve(APIService)
            # Access nested dependencies
            assert api.db is not None
            assert api.cache.db is not None
            results.append(api)
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=5.0)

    # Verify no deadlock (all threads completed)
    alive_threads = [t for t in threads if t.is_alive()]
    assert len(alive_threads) == 0, f"{len(alive_threads)} threads are deadlocked"

    # Verify no errors
    assert len(errors) == 0, f"Resolution errors: {errors}"
    assert len(results) == 20


@pytest.mark.slow
def test_sustained_load_memory_stability() -> None:
    """Verify memory usage is stable under sustained concurrent load.

    Requirement:No memory leaks under production load.
    Note: Marked as slow test, may be skipped in fast CI runs.
    """
    injector = ThreadSafeInjector()
    injector.register(Service, Service, scope=Scope.TRANSIENT)

    def worker() -> None:
        for _ in range(1000):
            svc = injector.resolve(Service)
            # Simulate usage
            _ = svc.value

    # Warm up to stabilize memory
    for _ in range(100):
        injector.resolve(Service)
    gc.collect()
    time.sleep(0.1)

    # Record baseline memory (approximation via object count)
    baseline_objects = len(gc.get_objects())

    # Sustained load
    threads = [threading.Thread(target=worker) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Force garbage collection
    gc.collect()
    time.sleep(0.1)

    # Check memory didn't grow significantly (allow 10% growth for GC variance)
    final_objects = len(gc.get_objects())
    growth_ratio = (final_objects - baseline_objects) / baseline_objects
    assert growth_ratio < 0.1, f"Memory growth detected: {growth_ratio:.1%}"


@pytest.mark.slow
def test_performance_does_not_degrade_under_contention() -> None:
    """Verify lock contention does not cause severe performance degradation.

    Requirement:P99 latency should remain acceptable under load.
    """
    injector = ThreadSafeInjector()
    injector.register(HeavyService, HeavyService, scope=Scope.SINGLETON)

    # Warm up
    injector.resolve(HeavyService)

    latencies: list[float] = []
    lock = threading.Lock()

    def worker() -> None:
        for _ in range(50):
            start = time.perf_counter()
            injector.resolve(HeavyService)
            elapsed = time.perf_counter() - start
            with lock:
                latencies.append(elapsed)

    threads = [threading.Thread(target=worker) for _ in range(20)]
    start_all = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    total_time = time.perf_counter() - start_all

    # Verify reasonable throughput (1000 resolutions should complete in < 5s)
    assert total_time < 5.0, f"Throughput too low: {len(latencies)} ops in {total_time:.2f}s"

    # Verify P99 latency is acceptable for singleton cache hits. Docker gate runs
    # this test inside a shared xdist/container scheduler, so use a scheduler-noise
    # budget there while keeping the local host threshold strict.
    latencies.sort()
    p99 = latencies[int(len(latencies) * 0.99)]
    if os.environ.get("DI_EFFECT_IN_DOCKER_GATE") == "1":
        max_p99 = 0.25
    else:
        max_p99 = 0.002 if sys.platform == "win32" else 0.001
    assert p99 < max_p99, f"P99 latency too high: {p99 * 1000:.2f}ms"
