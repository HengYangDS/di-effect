# Performance Benchmarks

This directory contains performance benchmarks for the di-effect core dependency injection system.

---

## Storage Location

Benchmark results are stored under `var/benchmarks` (not repo root) to keep the repository clean. If
you run benchmarks with `-o addopts=""`, the repository pytest hook still forces storage into
`var/benchmarks` to avoid generating a root `.benchmarks` directory.

---

## Why Benchmarks Are Separate

Benchmarks are excluded from normal test runs because:

1. pytest-xdist conflict: benchmarks require single-threaded execution, but normal tests use
   pytest-xdist (`-n auto`) for parallelization.

1. Time intensive: benchmarks run multiple rounds (100-1000) to get statistically valid results.
1. Different purpose: benchmarks track performance trends, not functional correctness.

---

## Running Benchmarks

### Quick Start

```bash
# Run all benchmarks with results
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only -v

# Auto-save results for comparison
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only --benchmark-autosave -v
```

### Using justfile

```bash
# Run benchmarks
just test-benchmark

# Save baseline
just benchmark-baseline name=initial

# Compare against baseline
just benchmark-compare
```

### Manual Commands

```bash
# Run specific benchmark group
python -m pytest tests/benchmarks/test_resolution.py -o addopts="" --benchmark-only -v

# Run with custom rounds
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only --benchmark-min-rounds=50 -v

# Save to specific file
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only --benchmark-json=var/benchmarks/my_run.json -v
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

- `test_compilation_with_cache`: Compilation plan caching
- `test_compilation_without_cache`: Fresh compilation
- `test_shared_plan_cache`: Shared plan reuse

Concurrency + graph scale ([`test_concurrency_graph.py`](test_concurrency_graph.py)):

- `test_large_graph_resolution`: Resolution on a larger dependency graph
- `test_singleton_concurrent_resolution`: Singleton contention under thread pool load

---

## Baseline Management

```bash
# Create initial baseline
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only --benchmark-autosave -v
python -m scripts.benchmarks.baseline save initial

# List all baselines
python -m scripts.benchmarks.baseline list

# Set specific baseline as current
python -m scripts.benchmarks.baseline set 1

# Compare current run against baseline
python -m scripts.benchmarks.compare --threshold 0.20
```

---

## Understanding Results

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

Current baseline (Windows, update for your environment):

- Simple resolution: ~45 us (22K ops/sec)
- Singleton cache hits: ~6 us (150K ops/sec)
- Deep resolution (5 levels): ~89 us (11K ops/sec)
- Wide resolution (5 deps): ~59 us (17K ops/sec)

Suggested gate thresholds:

- Core suite default threshold: 20% (`python -m scripts.benchmarks.compare --threshold 0.20 --fail`)
- Concurrency/graph suite stricter threshold: 15% (`--threshold 0.15 --fail`)

---

## Troubleshooting

### "Benchmarks are automatically disabled because xdist plugin is active"

This is expected when running with default `pytest` settings. Use `-o addopts=""` to override:

```bash
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only -v
```

### "Can't have both --benchmark-only and --benchmark-disable"

Default config includes `--benchmark-disable`. Override with `-o addopts=""`.

### No results shown

Make sure to use `--benchmark-only` (not `--benchmark-skip`):

```bash
# Correct
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only -v

# Incorrect - skips benchmarks
python -m pytest tests/benchmarks/ --benchmark-skip -v
```

---

## See Also

- [Performance Guide](../../docs/guides/perf/README.md)
- [Benchmark Documentation](../../docs/guides/perf/benchmarks.md)
- [CI Integration](../../docs/guides/perf/ci-integration.md)
