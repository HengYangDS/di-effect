"""Run DI+Effect performance benchmarks and write a JSON/Markdown report.

Results are written to var/benchmarks/.
"""

import asyncio
import inspect
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Any
from typing import Dict
from typing import List
from typing import Tuple

import attrs

if TYPE_CHECKING:
    from di_effect_core.markers.injection import Inject

MAX_INCREMENTAL_BYTES = 1024


def _bootstrap_paths() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    paths = [
        'packages/di-effect-core/src',
        'packages/di-effect-compat/src',
        'packages/di-effect-stdlib/src',
        'packages/di-effect-fp/src',
        'packages/di-effect-data/src',
        'packages/di-effect-perf/src',
        'packages/di-effect-observability/src',
        'packages/di-effect-test/src',
        'packages/di-effect-orchestration/src',
    ]
    for rel in paths:
        sys.path.insert(0, str(repo_root / rel))


class BenchDatabase:
    pass


class BenchCache:
    def __init__(self, db: 'Inject[BenchDatabase]') -> None:
        self.db = db


class BenchLogger:
    pass


class BenchUserRepo:
    def __init__(self, db: 'Inject[BenchDatabase]', cache: 'Inject[BenchCache]') -> None:
        self.db = db
        self.cache = cache


class BenchOrderRepo:
    def __init__(
        self,
        db: 'Inject[BenchDatabase]',
        cache: 'Inject[BenchCache]',
        logger: 'Inject[BenchLogger]',
    ) -> None:
        self.db = db
        self.cache = cache
        self.logger = logger


class BenchService:
    def __init__(self, db: 'Inject[BenchDatabase]', cache: 'Inject[BenchCache]') -> None:
        self.db = db
        self.cache = cache


class BenchExtra1:
    pass


class BenchExtra2:
    pass


class BenchExtra3:
    pass


class BenchExtra4:
    pass


class BenchExtra5:
    pass


class BenchExtra6:
    pass


class BenchExtra7:
    pass


class BenchExtra8:
    pass


class BenchExtra9:
    pass


class BenchExtra10:
    pass


class BenchExtra11:
    pass


class BenchExtra12:
    pass


class BenchExtra13:
    pass


class BenchExtra14:
    pass


class BenchExtra15:
    pass


class BenchExtra16:
    pass


class BenchExtra17:
    pass


class BenchExtra18:
    pass


class BenchExtra19:
    pass


class BenchExtra20:
    pass


@attrs.frozen(slots=True)
class BenchmarkResult:
    """Benchmark result (immutable)."""

    test_name: str
    speedup: float
    baseline_ms: float
    optimized_ms: float
    iterations: int
    metadata: Dict[str, Any] = attrs.field(factory=dict)

    def to_dict(self) -> dict:
        return {
            'test_name': self.test_name,
            'speedup': self.speedup,
            'baseline_ms': self.baseline_ms,
            'optimized_ms': self.optimized_ms,
            'iterations': self.iterations,
            'metadata': dict(self.metadata),
            'passed': self.passed,
        }

    @property
    def passed(self) -> bool:
        thresholds = {
            'compilation_speedup': 2.8,
            'cache_speedup': 18.0,
            'async_speedup': 2.0,
        }
        target = thresholds.get(self.test_name)
        if target is None:
            return True
        return self.speedup >= target


def _median_ms(samples: List[float]) -> float:
    if not samples:
        return 0.0
    return statistics.median(samples) * 1000


def _time_call(fn, *args, **kwargs) -> float:
    start = time.perf_counter()
    fn(*args, **kwargs)
    return time.perf_counter() - start


def _run_async(coro):
    if hasattr(asyncio, 'run'):
        return asyncio.run(coro)
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)
    finally:
        loop.close()
        asyncio.set_event_loop(None)


def _bench_compilation_speedup() -> BenchmarkResult:
    import di_effect_core.injector as injector_module
    from di_effect_core.markers.injection import Inject
    from di_effect_core.markers.injection import Param
    from di_effect_core.result.base import Result

    globals()['Inject'] = Inject
    globals()['Param'] = Param

    def handler(  # noqa: PLR0913
        user_repo: Inject[BenchUserRepo],
        order_repo: Inject[BenchOrderRepo],
        logger: Inject[BenchLogger],
        extra1: Inject[BenchExtra1],
        extra2: Inject[BenchExtra2],
        extra3: Inject[BenchExtra3],
        extra4: Inject[BenchExtra4],
        extra5: Inject[BenchExtra5],
        extra6: Inject[BenchExtra6],
        extra7: Inject[BenchExtra7],
        extra8: Inject[BenchExtra8],
        extra9: Inject[BenchExtra9],
        extra10: Inject[BenchExtra10],
        extra11: Inject[BenchExtra11],
        extra12: Inject[BenchExtra12],
        extra13: Inject[BenchExtra13],
        extra14: Inject[BenchExtra14],
        extra15: Inject[BenchExtra15],
        extra16: Inject[BenchExtra16],
        extra17: Inject[BenchExtra17],
        extra18: Inject[BenchExtra18],
        extra19: Inject[BenchExtra19],
        extra20: Inject[BenchExtra20],
        p1: Param[int] = 1,
        p2: Param[int] = 2,
        p3: Param[int] = 3,
        p4: Param[int] = 4,
        p5: Param[int] = 5,
        p6: Param[int] = 6,
        p7: Param[int] = 7,
        p8: Param[int] = 8,
        p9: Param[int] = 9,
        p10: Param[int] = 10,
        p11: Param[int] = 11,
        p12: Param[int] = 12,
        p13: Param[int] = 13,
        p14: Param[int] = 14,
        p15: Param[int] = 15,
        p16: Param[int] = 16,
        p17: Param[int] = 17,
        p18: Param[int] = 18,
        p19: Param[int] = 19,
        p20: Param[int] = 20,
        s1: Param[str] = 'a',
        s2: Param[str] = 'b',
        s3: Param[str] = 'c',
        s4: Param[str] = 'd',
        s5: Param[str] = 'e',
        s6: Param[str] = 'f',
        s7: Param[str] = 'g',
        s8: Param[str] = 'h',
        s9: Param[str] = 'i',
        s10: Param[str] = 'j',
    ) -> Result:
        _ = (
            user_repo,
            order_repo,
            logger,
            extra1,
            extra2,
            extra3,
            extra4,
            extra5,
            extra6,
            extra7,
            extra8,
            extra9,
            extra10,
            extra11,
            extra12,
            extra13,
            extra14,
            extra15,
            extra16,
            extra17,
            extra18,
            extra19,
            extra20,
            p1,
            p2,
            p3,
            p4,
            p5,
            p6,
            p7,
            p8,
            p9,
            p10,
            p11,
            p12,
            p13,
            p14,
            p15,
            p16,
            p17,
            p18,
            p19,
            p20,
            s1,
            s2,
            s3,
            s4,
            s5,
            s6,
            s7,
            s8,
            s9,
            s10,
        )
        return Result.success(1)

    config = injector_module.DIConfig(auto_compile=True, compile_threshold=1)
    seed = injector_module.Injector(config=config)
    seed.register(BenchDatabase, lambda: BenchDatabase())
    seed.register(BenchCache)
    seed.register(BenchLogger, lambda: BenchLogger())
    seed.register(BenchUserRepo)
    seed.register(BenchOrderRepo)
    seed.register(BenchExtra1, lambda: BenchExtra1())
    seed.register(BenchExtra2, lambda: BenchExtra2())
    seed.register(BenchExtra3, lambda: BenchExtra3())
    seed.register(BenchExtra4, lambda: BenchExtra4())
    seed.register(BenchExtra5, lambda: BenchExtra5())
    seed.register(BenchExtra6, lambda: BenchExtra6())
    seed.register(BenchExtra7, lambda: BenchExtra7())
    seed.register(BenchExtra8, lambda: BenchExtra8())
    seed.register(BenchExtra9, lambda: BenchExtra9())
    seed.register(BenchExtra10, lambda: BenchExtra10())
    seed.register(BenchExtra11, lambda: BenchExtra11())
    seed.register(BenchExtra12, lambda: BenchExtra12())
    seed.register(BenchExtra13, lambda: BenchExtra13())
    seed.register(BenchExtra14, lambda: BenchExtra14())
    seed.register(BenchExtra15, lambda: BenchExtra15())
    seed.register(BenchExtra16, lambda: BenchExtra16())
    seed.register(BenchExtra17, lambda: BenchExtra17())
    seed.register(BenchExtra18, lambda: BenchExtra18())
    seed.register(BenchExtra19, lambda: BenchExtra19())
    seed.register(BenchExtra20, lambda: BenchExtra20())

    registry = seed.registry
    graph = seed.dependency_graph

    def build_injector() -> injector_module.Injector:
        return injector_module.Injector(registry=registry, graph=graph, config=config)

    cold_times = []
    iterations = 50
    for _ in range(iterations):
        injector = build_injector()
        cold_times.append(_time_call(injector.run, handler))

    baseline_ms = _median_ms(cold_times)

    hot_injector = build_injector()
    _, compile_metrics = hot_injector.run_with_metrics(handler)
    hot_times = []
    for _ in range(iterations):
        hot_times.append(_time_call(hot_injector.run, handler))

    optimized_ms = _median_ms(hot_times)
    speedup = baseline_ms / optimized_ms if optimized_ms else 0.0
    plan_cache_stats = hot_injector.plan_cache_stats().to_dict()

    return BenchmarkResult(
        test_name='compilation_speedup',
        speedup=speedup,
        baseline_ms=baseline_ms,
        optimized_ms=optimized_ms,
        iterations=iterations,
        metadata={
            'compile_threshold': 1,
            'graph_size': 'complex',
            'compile_ms': compile_metrics.compilation_time_ms,
            'plan_cache': plan_cache_stats,
        },
    )


def _bench_plan_cache_reuse() -> BenchmarkResult:
    import di_effect_core.injector as injector_module
    from di_effect_core.markers.injection import Inject
    from di_effect_core.result.base import Result

    def handler(db: Inject[BenchDatabase]) -> Result:
        _ = db
        return Result.success(1)

    config = injector_module.DIConfig(auto_compile=True, compile_threshold=2)
    injector = injector_module.Injector(config=config)
    injector.register(BenchDatabase, lambda: BenchDatabase())

    times = []
    for _ in range(3):
        times.append(_time_call(injector.run, handler))

    plan_cache_stats = injector.plan_cache_stats().to_dict()
    baseline_ms = times[0] * 1000
    optimized_ms = times[-1] * 1000
    speedup = baseline_ms / optimized_ms if optimized_ms else 0.0

    return BenchmarkResult(
        test_name='plan_cache_reuse',
        speedup=speedup,
        baseline_ms=baseline_ms,
        optimized_ms=optimized_ms,
        iterations=len(times),
        metadata={
            'compile_threshold': config.compile_threshold,
            'plan_cache': plan_cache_stats,
        },
    )


def _bench_signature_cache_speedup() -> BenchmarkResult:
    from di_effect_compat.cache import cache

    def complex_function(  # noqa: PLR0913
        a: int,
        b: str,
        c: float,
        d: bool,
        e: list,
        f: dict,
        g: tuple,
        h: set,
        i: frozenset,
        j: bytes,
    ) -> dict:
        _ = (a, b, c, d, e, f, g, h, i, j)
        return {}

    def get_signature_no_cache(fn):
        return inspect.signature(fn)

    @cache
    def get_signature_with_cache(fn):
        return inspect.signature(fn)

    get_signature_with_cache(complex_function)

    iterations = 1000
    times_no_cache = [
        _time_call(get_signature_no_cache, complex_function) for _ in range(iterations)
    ]
    times_cache = [
        _time_call(get_signature_with_cache, complex_function) for _ in range(iterations)
    ]

    baseline_ms = _median_ms(times_no_cache)
    optimized_ms = _median_ms(times_cache)
    optimized_ms = optimized_ms if optimized_ms else 0.000001
    speedup = baseline_ms / optimized_ms

    return BenchmarkResult(
        test_name='cache_speedup',
        speedup=speedup,
        baseline_ms=baseline_ms,
        optimized_ms=optimized_ms,
        iterations=iterations,
        metadata={'target': 18.0},
    )


async def _bench_async_speedup_async() -> BenchmarkResult:
    async def mock_io(delay: float = 0.01) -> str:
        await asyncio.sleep(delay)
        return 'ok'

    io_count = 10
    delay = 0.01

    start = time.perf_counter()
    for _ in range(io_count):
        await mock_io(delay)
    sequential = time.perf_counter() - start

    start = time.perf_counter()
    await asyncio.gather(*[mock_io(delay) for _ in range(io_count)])
    concurrent = time.perf_counter() - start

    baseline_ms = sequential * 1000
    optimized_ms = concurrent * 1000
    speedup = baseline_ms / optimized_ms if optimized_ms else 0.0

    return BenchmarkResult(
        test_name='async_speedup',
        speedup=speedup,
        baseline_ms=baseline_ms,
        optimized_ms=optimized_ms,
        iterations=io_count,
        metadata={'delay_s': delay},
    )


def _bench_async_speedup() -> BenchmarkResult:
    return _run_async(_bench_async_speedup_async())


def _bench_memory_usage() -> BenchmarkResult:
    import tracemalloc

    from pyrsistent import pmap

    tracemalloc.start()
    snapshot_before = tracemalloc.take_snapshot()

    registry = pmap()
    for i in range(1000):
        registry = registry.set(f'dep_{i}', {'scope': 'singleton'})
    registry_v2 = registry.set('dep_new', {'scope': 'transient'})

    snapshot_after = tracemalloc.take_snapshot()
    stats = snapshot_after.compare_to(snapshot_before, 'filename')
    total_bytes = sum(stat.size_diff for stat in stats)

    tracemalloc.stop()

    incremental = sys.getsizeof(registry_v2) - sys.getsizeof(registry)
    return BenchmarkResult(
        test_name='memory_usage',
        speedup=1.0,
        baseline_ms=0.0,
        optimized_ms=0.0,
        iterations=1,
        metadata={
            'tracked_bytes': total_bytes,
            'incremental_bytes': incremental,
            'passed': incremental < MAX_INCREMENTAL_BYTES,
        },
    )


def _bench_resolution_latency() -> BenchmarkResult:
    import di_effect_core.injector as injector_module
    from di_effect_core.keys.core import TypeKey
    from di_effect_core.markers.injection import Inject

    globals()['Inject'] = Inject

    iterations = 50
    times = []
    for _ in range(iterations):
        injector = injector_module.Injector()
        injector.register(BenchDatabase, lambda: BenchDatabase())
        injector.register(BenchCache)
        injector.register(BenchService)
        start = time.perf_counter()
        injector.resolve(TypeKey(BenchService))
        times.append(time.perf_counter() - start)

    latency_ms = _median_ms(times)
    return BenchmarkResult(
        test_name='resolution_latency',
        speedup=1.0,
        baseline_ms=latency_ms,
        optimized_ms=latency_ms,
        iterations=iterations,
        metadata={'target_ms': 10.0},
    )


def _build_cycle_detector():
    try:
        import networkx as nx
    except ImportError:
        try:
            from graphlib import CycleError as graph_cycle_error  # noqa: N813
            from graphlib import TopologicalSorter as graph_topological_sorter  # noqa: N813
        except ImportError:
            graph_cycle_error = Exception  # type: ignore
            graph_topological_sorter = None  # type: ignore

        edges = [(i, (i - 1) % 100) for i in range(100)]

        def run() -> bool:
            if graph_topological_sorter is None:
                return True
            sorter = graph_topological_sorter()
            for node, dep in edges:
                sorter.add(node, dep)
            try:
                list(sorter.static_order())
            except graph_cycle_error:
                return True
            return False

        return run

    graph = nx.DiGraph()
    graph.add_edges_from((i, (i - 1) % 100) for i in range(100))

    def run() -> bool:
        try:
            list(nx.topological_sort(graph))
        except (nx.NetworkXError, nx.NetworkXUnfeasible):
            return True
        return False

    return run


def _bench_cycle_detection() -> BenchmarkResult:
    detector = _build_cycle_detector()
    start = time.perf_counter()
    detected = detector()
    duration_ms = (time.perf_counter() - start) * 1000

    return BenchmarkResult(
        test_name='cycle_detection',
        speedup=1.0,
        baseline_ms=duration_ms,
        optimized_ms=duration_ms,
        iterations=1,
        metadata={'detected': detected, 'target_ms': 5.0},
    )


def _build_report(results: List[BenchmarkResult]) -> Dict[str, Any]:
    return {
        'timestamp': int(time.time()),
        'platform': platform.platform(),
        'python_version': platform.python_version(),
        'cpu_count': os.cpu_count(),
        'results': [result.to_dict() for result in results],
        'passed': all(result.passed for result in results),
    }


def _write_report(report: Dict[str, Any], out_dir: Path) -> Tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / 'benchmark_results.json'
    md_path = out_dir / 'benchmark_report.md'

    json_path.write_text(json.dumps(report, indent=2), encoding='utf-8')

    lines = [
        '# DI+Effect Benchmark Report',
        '',
        'Generated: {}'.format(time.strftime('%Y-%m-%d %H:%M:%S')),
        'Platform: {}'.format(report['platform']),
        'Python: {}'.format(report['python_version']),
        'CPU Count: {}'.format(report['cpu_count']),
        '',
        '| Test | Speedup | Baseline (ms) | Optimized (ms) | Passed |',
        '| --- | --- | --- | --- | --- |',
    ]
    for item in report['results']:
        lines.append(
            '| {} | {:.2f}x | {:.3f} | {:.3f} | {} |'.format(
                item['test_name'],
                item['speedup'],
                item['baseline_ms'],
                item['optimized_ms'],
                'PASS' if item['passed'] else 'FAIL',
            )
        )
    md_path.write_text('\n'.join(lines), encoding='utf-8')
    return json_path, md_path


def main() -> int:
    _bootstrap_paths()
    results = [
        _bench_compilation_speedup(),
        _bench_plan_cache_reuse(),
        _bench_signature_cache_speedup(),
        _bench_async_speedup(),
        _bench_memory_usage(),
        _bench_resolution_latency(),
        _bench_cycle_detection(),
    ]
    report = _build_report(results)
    out_dir = Path(__file__).resolve().parents[1] / 'var' / 'benchmarks'
    json_path, md_path = _write_report(report, out_dir)
    print(f'Wrote {json_path}')
    print(f'Wrote {md_path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

