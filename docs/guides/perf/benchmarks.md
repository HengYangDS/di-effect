---
subject: di-effect:guides:perf:benchmarks
role: how-to
state: canonical
relations:
  part_of: README.md
---

# Benchmark Guide

The benchmarks measure dependency resolution in `di-effect-core`. They are pytest tests under
`tests/benchmarks` that use the `benchmark` fixture of pytest-benchmark, which the `test` dependency
group of the root `pyproject.toml` installs.

## What Is Measured

Each benchmark builds a fresh injector for every round and measures the call given below.

| Group               | Benchmark                              | Measured call                                                                     | Rounds |
| ------------------- | -------------------------------------- | --------------------------------------------------------------------------------- | ------ |
| `resolution`        | `test_simple_resolution`               | Resolve a class with two injected dependencies                                    | 200    |
| `resolution`        | `test_deep_resolution`                 | Resolve the top of a chain of five classes                                        | 100    |
| `resolution`        | `test_wide_resolution`                 | Resolve a class with five dependencies                                            | 100    |
| `cache`             | `test_singleton_cache_hits`            | Resolve a singleton that is already cached                                        | 1000   |
| `cache`             | `test_transient_no_cache`              | Resolve a chain of three transient classes                                        | 100    |
| `cache`             | `test_registry_cache_lookup`           | Three resolves on one injector                                                    | 100    |
| `compilation`       | `test_compilation_without_cache`       | Run a computation on an injector that has no plan for it                          | 100    |
| `compilation`       | `test_compilation_with_cache`          | Run a computation whose plan the injector has cached                              | 100    |
| `compilation`       | `test_shared_plan_cache`               | Run a computation whose plan another injector cached in a shared plan cache       | 50     |
| `concurrency_graph` | `test_large_graph_resolution`          | Resolve the root of a graph of sixteen classes                                    | 120    |
| `concurrency_graph` | `test_singleton_concurrent_resolution` | 32 resolves of one singleton of `ThreadSafeInjector` from a pool of eight threads | 80     |

The modules are [`test_resolution.py`](../../../tests/benchmarks/test_resolution.py),
[`test_cache.py`](../../../tests/benchmarks/test_cache.py),
[`test_compilation.py`](../../../tests/benchmarks/test_compilation.py) and
[`test_concurrency_graph.py`](../../../tests/benchmarks/test_concurrency_graph.py); the shared
fixture `simple_services` is in [`conftest.py`](../../../tests/benchmarks/conftest.py).

The three `compilation` benchmarks call `Injector.run`. It interprets a computation until the
computation has run `compile_threshold` times, then compiles a plan and caches it, and later runs
execute the cached plan. Their services are transient, so every round builds them; the shared
benchmark's two injectors share a registry and a dependency graph as well as the plan cache.

## Running The Benchmarks

The pytest settings in `.config/checks/pytest/pytest.toml` deselect the `benchmark` marker, so
`mise run check` and the `tests-*` Nox sessions do not run the benchmarks. No Nox session and no
mise task runs them. Run them with pytest from the repository root, in the environment that
`mise run bootstrap` prepares:

```bash
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. -m benchmark \
  --benchmark-only tests/benchmarks
```

[`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md) holds the commands that save a
run, list the saved runs and compare a run with a saved one, and it explains the result table.

Every benchmark here fixes its number of rounds with `benchmark.pedantic(..., rounds=N)`. The
options `--benchmark-min-rounds` and `--benchmark-warmup` apply to benchmarks that let the plugin
calibrate, so they change nothing here.

## Writing A Benchmark

```python
import pytest
from di_effect_core.injector.variants.core import Injector


@pytest.mark.benchmark(group="resolution")
def test_simple_resolution(benchmark, simple_services):
    """Benchmark the resolution of a class with two injected dependencies."""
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
    assert result.value == "C"
```

- Mark the test with `@pytest.mark.benchmark(group="...")`: the marker is what the default settings
  deselect and what `-m benchmark` selects.
- `benchmark.pedantic(run, setup=setup, rounds=N)` calls `setup` before each round, outside the
  measurement, and passes what it returns to `run`.
- Assert on the returned value, so that a benchmark that measures a broken call fails.

## Performance Targets

The decision records set no performance budget of their own and refer to this section. These are
targets. No check compares a result with them, and the benchmarks assert only the returned values.

| Target                   | Value       | Benchmarks                                                             |
| ------------------------ | ----------- | ---------------------------------------------------------------------- |
| Singleton cache speedup  | 20 times    | `test_singleton_cache_hits` against `test_transient_no_cache`          |
| Simple resolution        | Under 5 ms  | `test_simple_resolution`                                               |
| Deep resolution          | Under 10 ms | `test_deep_resolution`, which uses five levels                         |
| Wide resolution          | Under 8 ms  | `test_wide_resolution`, which uses five dependencies                   |
| Plan compilation speedup | 3 times     | `test_compilation_with_cache` against `test_compilation_without_cache` |

## See Also

- [Resource Limits Tuning](resource-limits-tuning.md)
- [Performance Troubleshooting Guide](troubleshooting.md)
