"""Benchmarks for progressive compilation speedup.

Tests that compilation plans are reused across injector instances,
providing significant speedup for repeated resolutions.

Target: 3x speedup (baseline: naive, optimized: plan cache)
"""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.benchmark(group='compilation')
def test_compilation_without_cache(benchmark: object, simple_services: object) -> None:
    """Benchmark resolution without compilation cache (baseline).

    This represents naive compilation where each resolution recompiles the execution plan.
    """
    ServiceA, ServiceB, ServiceC = simple_services

    def setup() -> object:
        # Fresh injector with compilation disabled
        injector = Injector(config=DIConfig(auto_compile=False))
        injector.register(ServiceA)
        injector.register(ServiceB)
        injector.register(ServiceC)
        return (injector,), {}

    def run(injector: object) -> object:
        return injector.resolve(ServiceC)

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert result.value == 'C'


@pytest.mark.benchmark(group='compilation')
def test_compilation_with_cache(benchmark: object, simple_services: object) -> None:
    """Benchmark resolution with compilation cache (optimized).

    This represents optimized compilation with plan caching enabled, reusing compiled plans across
    resolutions.
    """
    ServiceA, ServiceB, ServiceC = simple_services

    def setup() -> object:
        # Fresh injector with compilation enabled
        injector = Injector(config=DIConfig(auto_compile=True))
        injector.register(ServiceA)
        injector.register(ServiceB)
        injector.register(ServiceC)
        return (injector,), {}

    def run(injector: object) -> object:
        return injector.resolve(ServiceC)

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert result.value == 'C'


@pytest.mark.benchmark(group='compilation')
def test_shared_plan_cache(benchmark: object, simple_services: object) -> None:
    """Benchmark shared plan cache across injectors.

    Tests that multiple injector instances can share a compilation plan cache, avoiding redundant
    compilation work.
    """
    ServiceA, ServiceB, ServiceC = simple_services

    def setup() -> object:
        # Create injectors with shared plan cache
        config = DIConfig(auto_compile=True, share_plan_cache=True)
        injector1 = Injector(config=config)
        injector2 = Injector(config=config)

        for inj in (injector1, injector2):
            inj.register(ServiceA)
            inj.register(ServiceB)
            inj.register(ServiceC)

        return (injector1, injector2), {}

    def run(injector1: object, injector2: object) -> object:
        # Resolve from both injectors
        result1 = injector1.resolve(ServiceC)
        result2 = injector2.resolve(ServiceC)
        return result1, result2

    results = benchmark.pedantic(run, setup=setup, rounds=50)
    assert all(r.value == 'C' for r in results)
