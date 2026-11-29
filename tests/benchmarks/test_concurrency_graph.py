"""Benchmarks for concurrent access and larger dependency graphs."""

# ============================================================================
# Imports
# ============================================================================

from concurrent.futures import ThreadPoolExecutor

import pytest

from di_effect_core.injector.variants.core import Injector
from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.benchmark(group="concurrency_graph")
def test_large_graph_resolution(benchmark: object) -> None:
    """Benchmark resolution for a moderately large object graph."""

    class Leaf0:
        pass

    class Leaf1:
        pass

    class Leaf2:
        pass

    class Leaf3:
        pass

    class Leaf4:
        pass

    class Leaf5:
        pass

    class Leaf6:
        pass

    class Leaf7:
        pass

    class Leaf8:
        pass

    class Leaf9:
        pass

    class Leaf10:
        pass

    class Leaf11:
        pass

    class MidA:
        def __init__(
            self,
            a: Inject[Leaf0],
            b: Inject[Leaf1],
            c: Inject[Leaf2],
            d: Inject[Leaf3],
        ) -> None:
            self.count = len((a, b, c, d))

    class MidB:
        def __init__(
            self,
            a: Inject[Leaf4],
            b: Inject[Leaf5],
            c: Inject[Leaf6],
            d: Inject[Leaf7],
        ) -> None:
            self.count = len((a, b, c, d))

    class MidC:
        def __init__(
            self,
            a: Inject[Leaf8],
            b: Inject[Leaf9],
            c: Inject[Leaf10],
            d: Inject[Leaf11],
        ) -> None:
            self.count = len((a, b, c, d))

    class Root:
        def __init__(
            self,
            mid_a: Inject[MidA],
            mid_b: Inject[MidB],
            mid_c: Inject[MidC],
            leaf0: Inject[Leaf0],
            leaf6: Inject[Leaf6],
            leaf11: Inject[Leaf11],
        ) -> None:
            self.weight = mid_a.count + mid_b.count + mid_c.count + len((leaf0, leaf6, leaf11))

    def setup() -> object:
        injector = Injector()
        for dependency in (
            Leaf0,
            Leaf1,
            Leaf2,
            Leaf3,
            Leaf4,
            Leaf5,
            Leaf6,
            Leaf7,
            Leaf8,
            Leaf9,
            Leaf10,
            Leaf11,
            MidA,
            MidB,
            MidC,
            Root,
        ):
            injector.register(dependency, scope=Scope.SINGLETON)
        return (injector,), {}

    def run(injector: object) -> object:
        return injector.resolve(Root)

    result = benchmark.pedantic(run, setup=setup, rounds=120)
    assert result.weight == 15


@pytest.mark.benchmark(group="concurrency_graph")
def test_singleton_concurrent_resolution(benchmark: object) -> None:
    """Benchmark singleton resolution of the thread-safe injector under thread contention.

    The unit tests of `ThreadSafeInjector` hold that one instance results; this measures time.
    """

    class Shared:
        def __init__(self) -> None:
            self.token = "shared"

    def setup() -> object:
        injector = ThreadSafeInjector()
        injector.register(Shared, scope=Scope.SINGLETON)
        return (injector,), {}

    def run(injector: ThreadSafeInjector) -> list[Shared]:
        with ThreadPoolExecutor(max_workers=8) as executor:
            return list(executor.map(lambda _: injector.resolve(Shared), range(32)))

    instances = benchmark.pedantic(run, setup=setup, rounds=80)
    assert all(instance.token == "shared" for instance in instances)
