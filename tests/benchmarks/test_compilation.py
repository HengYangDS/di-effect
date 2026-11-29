"""Benchmarks for plan compilation.

`Injector.run` interprets a computation until the computation has run `compile_threshold` times,
then compiles an execution plan and caches it; later runs execute the cached plan. These benchmarks
run one computation without a plan, with a cached plan, and with a plan that another injector
compiled into a shared plan cache. The services are transient, so every run builds them.

Target: 3x speedup of a run with a cached plan over a run without one.
"""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result

# ============================================================================
# Private Helpers
# ============================================================================


def _computation(service: type) -> Computation:
    def use(value: Inject[service]) -> Result[Exception, str]:
        return Result.success(value.value)

    return Computation.from_function(use)


def _registered(services: tuple[type, ...], config: DIConfig) -> Injector:
    injector = Injector(config=config)
    for service in services:
        injector.register(service, scope=Scope.TRANSIENT)
    return injector


def _warm(injector: Injector, computation: Computation, config: DIConfig) -> None:
    for _ in range(config.compile_threshold):
        injector.run(computation)
    hits = injector.plan_cache_stats().hits
    injector.run(computation)
    assert injector.plan_cache_stats().hits == hits + 1


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.benchmark(group="compilation")
def test_compilation_without_cache(benchmark: object, simple_services: object) -> None:
    """Benchmark a run without a plan (baseline).

    Each round runs on a new injector, whose plan cache is empty, so the injector interprets the
    computation.
    """
    config = DIConfig()
    computation = _computation(simple_services[2])

    def setup() -> object:
        injector = _registered(simple_services, config)
        assert injector.plan_cache_stats().size == 0
        return (injector,), {}

    def run(injector: Injector) -> Result[Exception, str]:
        return injector.run(computation)

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert result.unwrap() == "C"


@pytest.mark.benchmark(group="compilation")
def test_compilation_with_cache(benchmark: object, simple_services: object) -> None:
    """Benchmark a run that executes a cached plan.

    Each round runs on a new injector that has run the computation until it compiled and cached its
    plan.
    """
    config = DIConfig()
    computation = _computation(simple_services[2])

    def setup() -> object:
        injector = _registered(simple_services, config)
        _warm(injector, computation, config)
        return (injector,), {}

    def run(injector: Injector) -> Result[Exception, str]:
        return injector.run(computation)

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert result.unwrap() == "C"


@pytest.mark.benchmark(group="compilation")
def test_shared_plan_cache(benchmark: object, simple_services: object) -> None:
    """Benchmark a run that executes a plan another injector compiled.

    Two injectors share a plan cache, a registry and a dependency graph; the first compiles and
    caches the plan, and the second, measured, executes it.
    """
    config = DIConfig(share_plan_cache=True)
    computation = _computation(simple_services[2])

    def setup() -> object:
        first = _registered(simple_services, config)
        _warm(first, computation, config)
        second = Injector(config=config, registry=first.registry, graph=first.dependency_graph)
        return (second,), {}

    def run(injector: Injector) -> Result[Exception, str]:
        return injector.run(computation)

    result = benchmark.pedantic(run, setup=setup, rounds=50)
    assert result.unwrap() == "C"
