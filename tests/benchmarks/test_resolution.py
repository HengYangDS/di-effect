"""Benchmarks for dependency resolution performance.

Tests the core dependency resolution mechanism,
including cycle detection and depth limits.
"""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.injector.core import Injector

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

    Tests resolution with 10-level dependency chain.
    """

    # Create 10-level chain
    services = []
    for i in range(10):
        if i == 0:

            class Service(object):
                def __init__(self, _level=i):
                    self.level = _level

        else:
            prev = services[-1]

            class Service(object):
                def __init__(self, dep: prev, _level=i):
                    self.dep = dep
                    self.level = _level

        Service.__name__ = f'Service{i}'
        Service.__qualname__ = f'Service{i}'
        services.append(Service)

    def setup():
        injector = Injector()
        for service in services:
            injector.register(service)
        return (injector,), {}

    def run(injector):
        return injector.resolve(services[-1])

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert result.level == 9


@pytest.mark.benchmark(group='resolution')
def test_wide_resolution(benchmark):
    """Benchmark wide dependency resolution.

    Tests resolution of a service with many direct dependencies (10).
    """

    # Create services
    deps = []
    for i in range(10):

        class Dep(object):
            def __init__(self, _value=i):
                self.value = _value

        Dep.__name__ = f'Dep{i}'
        Dep.__qualname__ = f'Dep{i}'
        deps.append(Dep)

    # Create service with all deps
    class WideService:
        def __init__(self, **kwargs):
            self.deps = kwargs

    # Build constructor with all deps
    import inspect

    params = [
        inspect.Parameter(f'dep{i}', inspect.Parameter.KEYWORD_ONLY, annotation=dep)
        for i, dep in enumerate(deps)
    ]
    sig = inspect.Signature(params)
    WideService.__signature__ = sig

    def setup():
        injector = Injector()
        for dep in deps:
            injector.register(dep)
        injector.register(WideService)
        return (injector,), {}

    def run(injector):
        return injector.resolve(WideService)

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert len(result.deps) == 10
