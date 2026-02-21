# Performance Benchmarks

This directory contains performance benchmarks for the di-effect core dependency injection system.

______________________________________________________________________

## Storage Location

Benchmark results are stored under `var/benchmarks` (not root) to keep the repository clean.
If you run benchmarks with `-o addopts=""`, the repository pytest hook still forces storage into
`var/benchmarks` to avoid generating a root `.benchmarks` directory.

______________________________________________________________________

## Why Benchmarks Are Separate

Benchmarks are excluded from normal test runs because:

1. **pytest-xdist conflict**: Benchmarks require single-threaded execution, but normal tests use `pytest-xdist` (`-n auto`) for parallelization
1. **Time intensive**: Benchmarks run multiple rounds (100-1000) to get statistically valid results
1. **Different purpose**: Benchmarks track performance trends, not functional correctness

______________________________________________________________________

## Running Benchmarks

### Quick Start

```bash
# Run all benchmarks with results
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only -v

# Auto-save results for comparison
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only --benchmark-autosave -v
```

### Using Makefile (if available)

```bash
# Run benchmarks
make test-benchmark

# Save baseline
make benchmark-baseline NAME=initial

# Compare against baseline
make benchmark-compare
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

______________________________________________________________________

## Benchmark Groups

### Resolution (`test_resolution.py`)

- `test_simple_resolution`: 2-level dependency chain
- `test_deep_resolution`: 5-level dependency chain
- `test_wide_resolution`: 5 parallel dependencies

### Cache (`test_cache.py`)

- `test_singleton_cache_hits`: Singleton scope caching
- `test_transient_no_cache`: Transient scope (baseline)
- `test_registry_cache_lookup`: Registry lookup performance

### Compilation (`test_compilation.py`)

- `test_compilation_with_cache`: Compilation plan caching
- `test_compilation_without_cache`: Fresh compilation
- `test_shared_plan_cache`: Shared plan reuse

______________________________________________________________________

## Baseline Management

```bash
# Create initial baseline
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only --benchmark-autosave -v
python scripts/benchmarks/baseline.py save initial

# List all baselines
python scripts/benchmarks/baseline.py list

# Set specific baseline as current
python scripts/benchmarks/baseline.py set 1

# Compare current run against baseline
python scripts/benchmarks/compare.py --threshold 0.20
```

______________________________________________________________________

## Understanding Results

```
Name (time in us)              Min      Max      Mean    StdDev   Median    IQR  Outliers  OPS (Kops/s)  Rounds
-----------------------------------------------------------------------------------------------------------------
test_simple_resolution     34.3000  707.7000  45.2590  58.9203  36.7000  1.6000      4;18       22.0951     200
```

- **Min/Max**: Fastest and slowest single execution
- **Mean**: Average time across all rounds
- **Median**: Middle value (less affected by outliers)
- **StdDev**: Standard deviation (consistency indicator)
- **OPS**: Operations per second (1 / Mean)
- **Rounds**: Number of iterations run

______________________________________________________________________

## Performance Expectations

Current baseline (Python 3.14, Windows):

- Simple resolution: ~45 μs (22K ops/sec)
- Singleton cache hits: ~6 μs (150K ops/sec) ⚡
- Deep resolution (5 levels): ~89 μs (11K ops/sec)
- Wide resolution (5 deps): ~59 μs (17K ops/sec)

______________________________________________________________________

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
# ✅ Correct
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only -v

# ❌ Wrong - skips benchmarks
python -m pytest tests/benchmarks/ --benchmark-skip -v
```

______________________________________________________________________

## See Also

- [Performance Guide](../../docs/ssot/guides/perf/README.md)
- [Benchmark Documentation](../../docs/ssot/guides/perf/01_BENCHMARKS.md)
- [CI Integration](../../docs/ssot/guides/perf/04_CI_INTEGRATION.md)
