# Performance Benchmarks

This directory contains performance benchmarks for the di-effect core dependency injection system.

---

## Storage Location

pytest-benchmark saves results only when asked (`--benchmark-save`, `--benchmark-autosave`), under
its storage directory. Pass `--benchmark-storage=file://build/runtime/work/benchmarks` with every
saving or comparing run, as the commands below do: the plugin's own default is a `.benchmarks`
directory in the repository root.

---

## Why Benchmarks Are Separate

Benchmarks are excluded from normal test runs because:

1. Selection: the pytest settings deselect the `benchmark` marker (`-m "not benchmark"`), and
   benchmarks need a single process, without pytest-xdist workers.
1. Time intensive: benchmarks run multiple rounds (100-1000) to get statistically valid results.
1. Different purpose: benchmarks track performance trends, not functional correctness.

---

## Running Benchmarks

### Quick Start

Run from the repository root, in the environment that `mise run bootstrap` prepares. The later
`-m benchmark` replaces the settings' `-m "not benchmark"`.

```bash
# Run all benchmarks with results
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. -m benchmark \
  --benchmark-only tests/benchmarks

# Auto-save results for comparison
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. -m benchmark \
  --benchmark-only --benchmark-autosave --benchmark-storage=file://build/runtime/work/benchmarks tests/benchmarks
```

### Manual Commands

Each benchmark fixes its rounds with `benchmark.pedantic(..., rounds=N)`, so the plugin's
`--benchmark-min-rounds` and `--benchmark-warmup` change nothing.

```bash
# Run specific benchmark group
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. -m benchmark \
  --benchmark-only tests/benchmarks/test_resolution.py

# Save to specific file
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. -m benchmark \
  --benchmark-only --benchmark-json=build/runtime/work/benchmarks/my_run.json tests/benchmarks
```

---

## Benchmark Groups

Resolution ([`test_resolution.py`](test_resolution.py)):

- `test_simple_resolution`: 2-level dependency chain
- `test_deep_resolution`: 5-level dependency chain
- `test_wide_resolution`: 5 parallel dependencies

Cache ([`test_cache.py`](test_cache.py)):

- `test_singleton_cache_hits`: Singleton scope caching
- `test_transient_no_cache`: Transient scope (baseline)
- `test_registry_cache_lookup`: Registry lookup performance

Compilation ([`test_compilation.py`](test_compilation.py)):

- `test_compilation_with_cache`: A run that executes a cached plan
- `test_compilation_without_cache`: A run without a plan (baseline)
- `test_shared_plan_cache`: A run that executes a plan another injector cached in a shared cache

Concurrency + graph scale ([`test_concurrency_graph.py`](test_concurrency_graph.py)):

- `test_large_graph_resolution`: Resolution on a larger dependency graph
- `test_singleton_concurrent_resolution`: Singleton contention of `ThreadSafeInjector` under thread
  pool load

---

## Baseline Management

pytest-benchmark numbers each saved run; a comparison names the run it reads.

```bash
# Create initial baseline
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. -m benchmark \
  --benchmark-only --benchmark-save=initial --benchmark-storage=file://build/runtime/work/benchmarks tests/benchmarks

# List all baselines
uv run --frozen pytest-benchmark --storage=file://build/runtime/work/benchmarks list

# Compare current run against baseline 0001 and fail on a mean more than 20% slower
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. -m benchmark \
  --benchmark-only --benchmark-compare=0001 --benchmark-compare-fail=mean:20% \
  --benchmark-storage=file://build/runtime/work/benchmarks tests/benchmarks
```

---

## Understanding Results

The row below shows the columns of a report; its numbers are an example, not a baseline.

```text
Name (time in us)              Min      Max      Mean    StdDev   Median    IQR  Outliers  OPS (Kops/s)  Rounds
---
test_simple_resolution     34.3000  707.7000  45.2590  58.9203  36.7000  1.6000      4;18       22.0951     200
```

- Min/Max: fastest and slowest single execution
- Mean: average time across all rounds
- Median: middle value (less affected by outliers)
- StdDev: standard deviation (consistency indicator)
- OPS: operations per second (1 / Mean)
- Rounds: number of iterations run

---

## Performance Expectations

No baseline is kept here: timings from one machine do not carry over to another. Save a baseline
on the machine you compare on, as above, and compare later runs against it.

Suggested gate thresholds:

- Core suite default threshold: 20% (`--benchmark-compare-fail=mean:20%`)
- Concurrency/graph suite stricter threshold: 15% (`--benchmark-compare-fail=mean:15%`)

---

## Troubleshooting

### "Benchmarks are automatically disabled because xdist plugin is active"

Run benchmarks without `-n`: pytest-benchmark measures nothing under pytest-xdist workers.

### No tests ran

The pytest settings deselect benchmarks. Pass `-m benchmark` after the settings, with
`--benchmark-only` (not `--benchmark-skip`):

```bash
# Correct
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. -m benchmark \
  --benchmark-only tests/benchmarks

# Incorrect - the settings deselect every benchmark
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. tests/benchmarks
```

---

## See Also

- [Performance Guide](../../docs/guides/perf/README.md)
- [Benchmark Documentation](../../docs/guides/perf/benchmarks.md)
