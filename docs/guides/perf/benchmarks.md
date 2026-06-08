# Benchmark Guide

- **Status**: Active
- **Last Updated**: 2026-04-18
- **Reference map**: [Docs Index](../../README.md)
- **Back**: [Docs Index](../../README.md)

## Overview

Performance benchmarks validate that di-effect meets performance targets and detect regressions. All
benchmarks use pytest + pytest-benchmark for consistency and standard tooling.

### Key Principles

1. **Reproducibility**: Same environment = same results
1. **Standard Tooling**: Use pytest-benchmark (no custom runners)
1. **Clear Separation**: Tests in
   [`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md), tools in
   `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py`
   ([implementation][proof-benchmark-baseline-implementation]) and
   `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py`
   ([implementation][proof-benchmark-compare-implementation]), data in `var/benchmarks/`
1. **Regression Detection**: Compare against versioned baselines

---

## Canonical Successors

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Root["di-effect/"]
  Root --> Tests["tests/benchmarks"]
  Root --> Commands["di-effect test benchmark"]
  Root --> Var["var/benchmarks"]

  Tests --> Conftest["conftest.py"]
  Tests --> TestComp["test_comp.py"]
  Tests --> TestCache["test_cache.py"]
  Tests --> TestRes["test_res.py"]

  Scripts --> Baseline["baseline.py"]
  Scripts --> Compare["compare.py"]

  Var --> BaselineDir[".baseline"]
  BaselineDir --> BaselineInit["0001_initial.json"]
  BaselineDir --> BaselineCur["current.json"]
  BaselineDir --> BaselineTxt["current.txt"]
  Var --> Latest["latest.json"]

  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Root,Tests,Scripts,Var,Conftest,TestComp,TestCache,TestRes,Baseline,Compare,BaselineDir,BaselineInit,BaselineCur,BaselineTxt,Latest step
```

Note: `test_comp.py` maps to `test_compilation.py`; `test_res.py` maps to `test_resolution.py`.

---

## Notes

### Basic Structure

Benchmarks are pytest tests using the `benchmark` fixture:

```python
import pytest
from di_effect_core.injector.variants.core import Injector


@pytest.mark.benchmark(group="resolution")
def test_simple_resolution(benchmark, simple_services):
    """Benchmark simple dependency resolution."""
    ServiceA, ServiceB, ServiceC = simple_services

    def setup():
        injector = Injector()
        injector.register(ServiceA)
        injector.register(ServiceB)
        injector.register(ServiceC)
        return (injector,), {}

    def run(injector):
        return injector.resolve(ServiceC)

    result = benchmark.pedantic(run, setup=setup, rounds=100)
    assert result.value == "C"
```

### Benchmark Groups

Use `@pytest.mark.benchmark(group="...")` to organize benchmarks:

- `compilation`: Compilation and plan caching
- `cache`: Singleton and registry caching
- `resolution`: Dependency resolution performance
- `async`: Async concurrency performance
- `memory`: Memory usage benchmarks

### Fixtures

Use shared fixtures from [`tests/benchmarks/conftest.py`](../../../tests/benchmarks/conftest.py) for
common setup:

```python
# tests/benchmarks/conftest.py
@pytest.fixture
def simple_services():
    """Create simple test services."""

    class ServiceA:
        def __init__(self):
            self.value = "A"

    # ...
    return ServiceA, ServiceB, ServiceC
```

---

## Running Benchmarks

### Quick Run

```bash
# Run all benchmarks
di-effect test benchmarks -- -v

# Run specific group
di-effect test benchmarks -- -v -m benchmark --benchmark-group=compilation

# Run specific file
di-effect test benchmarks -- tests/benchmarks/test_cache.py -v
```

### Save Results

```bash
# Save results as JSON for comparison
di-effect test benchmarks

# Disable pytest output, show only benchmark table
di-effect test benchmarks --no-benchmark-only -- --benchmark-only
```

### Benchmark Options

```bash
# More rounds for accuracy
di-effect test benchmarks -- --benchmark-min-rounds=200

# Warmup rounds
di-effect test benchmarks -- --benchmark-warmup=on

# Compare with previous run
di-effect test benchmarks -- --benchmark-compare

# Histogram
di-effect test benchmarks -- --benchmark-histogram=var/benchmarks/histogram
```

---

## Managing Baselines

### Save Baseline

After running benchmarks, save results as a baseline:

```bash
# Run benchmarks
di-effect test benchmarks

# Save as baseline
di-effect test benchmark baseline save initial
```

This creates a versioned snapshot: `var/benchmarks/.baseline/0001_initial_YYYYMMDD.json`

### List Baselines

```bash
di-effect test benchmark baseline list
```

Output:

```text
Available baselines:

  0001_initial_20260219.json          10 benchmarks, 25.3KB (current)
  0002_optimization_20260220.json     10 benchmarks, 25.1KB
```

### Switch Baseline

```bash
# Set baseline #1 as current
di-effect test benchmark baseline set 1
```

---

## Regression Detection

### Compare Against Baseline

```bash
# Compare latest results against current baseline
di-effect test benchmark compare
```

Output:

```text
BENCHMARK COMPARISON

IMPROVEMENTS (2):

  test_compilation_with_cache     15.23ms -> 12.45ms (-18.3%)
  test_singleton_cache_hits        2.34ms ->  1.89ms (-19.2%)

REGRESSIONS (1):

  test_deep_resolution             8.12ms ->  9.87ms (+21.5%)

UNCHANGED (7):

  test_simple_resolution           3.45ms (+2.1%)
  ...

SUMMARY: 2 improved, 1 regressed, 7 unchanged (10 total)
```

### CI Integration

Fail build on regressions:

```bash
# Exit code 1 if any regressions found
di-effect test benchmark compare --fail

# Allow up to 15% regression
di-effect test benchmark compare --threshold 0.15 --fail
```

---

## Performance Targets

### Compilation Speedup

**Target**: 3x speedup with plan caching

- Baseline: `test_compilation_without_cache`
- Optimized: `test_compilation_with_cache`
- Threshold: 3.0x or better

### Cache Speedup

**Target**: 20x speedup with singleton caching

- Baseline: `test_transient_no_cache`
- Optimized: `test_singleton_cache_hits`
- Threshold: 20.0x or better

### Resolution Performance

**Target**: Sub-10ms for typical dependency graphs

- Simple (2-level): < 5ms
- Deep (10-level): < 10ms
- Wide (10 deps): < 8ms

---

## Troubleshooting

### Issue: Inconsistent Results

**Cause**: System noise, background processes

**Solution**:

```bash
# Increase rounds for more stable median
di-effect test benchmarks -- --benchmark-min-rounds=500

# Disable other processes
# Close browser, IDE, etc.
```

### Issue: "No baseline found"

**Cause**: Haven't created baseline yet

**Solution**:

```bash
# Run benchmarks
di-effect test benchmarks

# Create initial baseline
di-effect test benchmark baseline save initial
```

### Issue: All tests show regression

**Cause**: Running on slower machine or Python version

**Solution**:

```bash
# Create new baseline for this environment
di-effect test benchmarks
di-effect test benchmark baseline save ci_current
```

---

## Best Practices

### Consistent Environment

- Use same Python version for baselines (3.13 recommended)
- Same machine/VM specifications
- Minimal background processes

### Meaningful Names

```python
# Good
def test_singleton_cache_hits(benchmark):
    """Benchmark singleton caching performance."""


# Bad
def test_perf1(benchmark):
    """Test performance."""
```

### Separate Setup from Benchmark

Use `benchmark.pedantic()` to exclude setup time:

```python
def setup():
    # Expensive setup (not benchmarked)
    injector = create_complex_injector()
    return (injector,), {}


def run(injector):
    # Only this is benchmarked
    return injector.resolve(Service)


benchmark.pedantic(run, setup=setup, rounds=100)
```

### Assertions

Always assert results are valid:

```python
result = benchmark(resolve_service)
assert result is not None
assert result.value == "expected"
```

### Grouping

Group related benchmarks:

```python
@pytest.mark.benchmark(group="cache")
def test_singleton_cache(benchmark): ...


@pytest.mark.benchmark(group="cache")
def test_registry_cache(benchmark): ...
```

---

## See Also

- [pytest-benchmark documentation](https://pytest-benchmark.readthedocs.io/en/latest/)
- [Resource Limits Tuning](resource-limits-tuning.md)
- [Metrics Aggregation](README.md#metrics-aggregation)

[proof-benchmark-baseline-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py
[proof-benchmark-compare-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py
