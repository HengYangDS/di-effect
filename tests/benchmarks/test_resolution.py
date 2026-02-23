"""Benchmarks for dependency resolution performance.

Tests the core dependency resolution mechanism, including cycle detection and depth limits.
"""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.benchmark(group='resolution')
def test_simple_resolution(benchmark, simple_services):
    """Benchmark simple dependency resolution.

    Tests resolution of a service with 2-level dependency chain:
    ServiceC -> ServiceB -> ServiceA
    """
    ServiceA, ServiceB, ServiceC = simple_services

    def setup():
        injector = Injector()
        injector.register(ServiceA)
        injector.register(ServiceB)
        injector.register(ServiceC)
        return (injector,), {}

    def run(injector):
        return injector.resolve(ServiceC)

    result = benchmark.pedantic(run, setup=setup, rounds=200)
    assert result.value == 'C'


@pytest.mark.benchmark(group='resolution')
def test_deep_resolution(benchmark):
    """Benchmark deep dependency resolution.

    Tests resolution with 5-level dependency chain.
    """

    # Define explicit 5-level dependency chain
    class Level0:
        def __init__(self):
            self.level = 0

    class Level1:
        def __init__(self, dep: Inject[Level0]):
            self.dep = dep
            self.level = 1

    class Level2:
        def __init__(self, dep: Inject[Level1]):
            self.dep = dep
            self.level = 2

    class Level3:
        def __init__(self, dep: Inject[Level2]):
            self.dep = dep
            self.level = 3

    class Level4:
        def __init__(self, dep: Inject[Level3]):
            self.dep = dep
            self.level = 4

    def setup():
        injector = Injector()
        injector.register(Level0)
        injector.register(Level1)
        injector.register(Level2)
        injector.register(Level3)
        injector.register(Level4)
        return (injector,), {}

    def run(injector):
        return injector.resolve(Level4)

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert result.level == 4


@pytest.mark.benchmark(group='resolution')
def test_wide_resolution(benchmark):
    """Benchmark wide dependency resolution.

    Tests resolution of a service with 5 direct dependencies.
    """

    # Define explicit dependency services
    class Dep0:
        def __init__(self):
            self.value = 0

    class Dep1:
        def __init__(self):
            self.value = 1

    class Dep2:
        def __init__(self):
            self.value = 2

    class Dep3:
        def __init__(self):
            self.value = 3

    class Dep4:
        def __init__(self):
            self.value = 4

    class WideService:
        def __init__(
            self,
            dep0: Inject[Dep0],
            dep1: Inject[Dep1],
            dep2: Inject[Dep2],
            dep3: Inject[Dep3],
            dep4: Inject[Dep4],
        ):
            self.deps = [dep0, dep1, dep2, dep3, dep4]

    def setup():
        injector = Injector()
        injector.register(Dep0)
        injector.register(Dep1)
        injector.register(Dep2)
        injector.register(Dep3)
        injector.register(Dep4)
        injector.register(WideService)
        return (injector,), {}

    def run(injector):
        return injector.resolve(WideService)

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert len(result.deps) == 5
