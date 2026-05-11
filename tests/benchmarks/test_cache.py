"""Benchmarks for signature cache speedup.

Tests caching of type signature resolution,
which significantly reduces overhead for repeated type lookups.

Target: 20x speedup (baseline: no cache, optimized: with cache)
"""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.benchmark(group='cache')
def test_singleton_cache_hits(benchmark: object, simple_services: object) -> None:
    """Benchmark singleton cache performance.

    Singleton-scoped services should be cached after first resolution, providing significant speedup
    on subsequent resolutions.
    """
    ServiceA, ServiceB, ServiceC = simple_services

    def setup() -> object:
        injector = Injector()
        injector.register(ServiceA, scope=Scope.SINGLETON)
        injector.register(ServiceB, scope=Scope.SINGLETON)
        injector.register(ServiceC, scope=Scope.SINGLETON)

        # Warm up cache
        injector.resolve(ServiceC)
        return (injector,), {}

    def run(injector: object) -> object:
        # Should hit cache
        return injector.resolve(ServiceC)

    result = benchmark.pedantic(run, setup=setup, rounds=1000)
    assert result.value == 'C'


@pytest.mark.benchmark(group='cache')
def test_transient_no_cache(benchmark: object, simple_services: object) -> None:
    """Benchmark transient resolution (baseline without caching).

    Transient services are created fresh each time,
    so no caching benefit - useful as baseline.
    """
    ServiceA, ServiceB, ServiceC = simple_services

    def setup() -> object:
        injector = Injector()
        injector.register(ServiceA, scope=Scope.TRANSIENT)
        injector.register(ServiceB, scope=Scope.TRANSIENT)
        injector.register(ServiceC, scope=Scope.TRANSIENT)
        return (injector,), {}

    def run(injector: object) -> object:
        return injector.resolve(ServiceC)

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert result.value == 'C'


@pytest.mark.benchmark(group='cache')
def test_registry_cache_lookup(benchmark: object, simple_services: object) -> None:
    """Benchmark registry key lookup performance.

    Tests the performance of dependency registry lookups, which should be optimized with internal
    caching.
    """
    ServiceA, ServiceB, ServiceC = simple_services

    def setup() -> object:
        injector = Injector()
        injector.register(ServiceA)
        injector.register(ServiceB)
        injector.register(ServiceC)
        return (injector,), {}

    def run(injector: object) -> object:
        # Multiple lookups to test cache
        injector.resolve(ServiceA)
        injector.resolve(ServiceB)
        return injector.resolve(ServiceC)

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert result.value == 'C'
