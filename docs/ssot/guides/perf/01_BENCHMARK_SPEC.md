# DI+Effect Framework - Benchmark Specification

- **Version**: 1.5 (align runbook commands + compare CLI)
- **Date**: 2026-02-14
- **Status**: Active
- **Role**: Specification
- **Goal**: Validate performance targets
- **ADR-011**: All benchmarks return BenchmarkResult objects; tests verify and report
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Table of Contents

- [Overview](#overview)
- [Test Environment Requirements](#test-environment-requirements)
- [Core Performance Metrics](#core-performance-metrics)
- [ADR Budget Targets (SSOT)](#adr-budget-targets---ssot)
- [Test 1: Progressive Compilation Speedup](#test-1-progressive-compilation-speedup)
- [Test 2: Signature Cache Speedup](#test-2-signature-cache-speedup)
- [Test 3: Async Concurrency Speedup](#test-3-async-concurrency-speedup)

**Continued**:
- [Test 4: Memory Usage Optimization](#test-4-memory-usage-optimization)
- [Test 5: Dependency Resolution Performance](#test-5-dependency-resolution-performance)
- [Benchmark Tools and Scaffolding](#benchmark-tools-and-scaffolding)
- [CI Integration Plan](#ci-integration-plan)
- [Report Format](#report-format)

---

## Overview

### Purpose

This specification defines performance benchmarks for the DI+Effect framework to:

1. **Validate performance targets**: Confirm documented targets (3x, 20x, 2x) are met or adjusted with evidence
2. **Detect regressions**: Automatically detect performance degradation during changes
3. **Guide optimization**: Identify bottlenecks and direct optimization work
4. **Build confidence**: Provide reproducible performance data

### Principles

- **Reproducibility**: All tests must be reproducible in the same environment
- **Isolation**: Each test runs independently to avoid interference
- **Realism**: Scenarios should be close to real usage
- **Stability**: Allow +/-10% variance; use median of multiple runs
- **Transparency**: Benchmark code is open; results are public
- **ADR-011**: Benchmark functions return data objects, no direct printing (see "Data Class Definition")

### Data Class Definition - ADR-011

All benchmark functions must return a `BenchmarkResult` object:

```python
# benchmarks/results.py
from typing import Any, Dict
from di_effect_compat.attrs import frozen, field

@frozen(slots=True)
class BenchmarkResult:
    """Benchmark result (immutable)."""
    test_name: str # test name
    speedup: float # speedup factor
    baseline_ms: float # baseline time (ms)
    optimized_ms: float # optimized time (ms)
    iterations: int # number of iterations
    metadata: Dict[str, Any] = field(factory=dict) # extra metadata

    def to_dict(self) -> dict:
        """Convert to dict (JSON-serializable)."""
        return {
            'test_name': self.test_name,
            'speedup': self.speedup,
            'baseline_ms': self.baseline_ms,
            'optimized_ms': self.optimized_ms,
            'iterations': self.iterations,
            'metadata': dict(self.metadata)
        }

    @property
    def passed(self) -> bool:
        """Whether thresholds are met (per-test thresholds)."""
        thresholds = {
            'compilation_speedup': 2.8,
            'cache_speedup': 18.0,
            'async_speedup': 2.0,
        }
        return self.speedup >= thresholds.get(self.test_name, 1.0)
```

**Metadata guidance**:

- For progressive compilation benchmarks, include `compile_ms` and `plan_cache` stats
  (hits/misses/evictions/size) to make compile/cache behavior observable.

**Usage pattern**:

```python
# Usage pattern helpers
from typing import Any
import json
import time

from benchmarks.results import BenchmarkResult

TARGET = 1.0

# 1. Benchmark function: returns data object
def bench_compilation_speedup() -> BenchmarkResult:
    # collect timing samples and compute summary statistics
    baseline = 1.0
    optimized = 0.4
    speedup = baseline / optimized
    return BenchmarkResult(
        test_name='compilation_speedup',
        speedup=speedup,
        baseline_ms=baseline * 1000,
        optimized_ms=optimized * 1000,
        iterations=10000
    )

# 2. Test function: validates performance target (no output)
def test_compilation_speedup() -> Any:
    result = bench_compilation_speedup()
    assert result.speedup >= 2.8, (
        f"Speedup {result.speedup:.2f}x below target (2.8x)"
    )
    # Do not print here; pytest reports pass/fail

# 3. CI report generator: JSON output
def generate_benchmark_report() -> Any:
    results = [bench1(), bench2(), bench3()]
    report = {
        'timestamp': time.time(),
        'benchmarks': [r.to_dict() for r in results],
        'passed': all(r.passed for r in results)
    }
    with open('var/benchmarks/benchmark_results.json', 'w') as f:
        json.dump(report, f, indent=2)
        return report

# 4. Human-readable summary: return formatted lines
def build_benchmark_summary(report: Any) -> Any:
    """Optional: build a human-readable summary."""
    lines = []
    for bench in report['benchmarks']:
        status = 'PASS' if bench['speedup'] >= TARGET else 'FAIL'
        lines.append(f"{status} {bench['test_name']}: {bench['speedup']:.2f}x")
    return lines

def bench1() -> Any:
    return bench_compilation_speedup()

def bench2() -> Any:
    return bench_compilation_speedup()

def bench3() -> Any:
    return bench_compilation_speedup()
```

### Performance Baseline

**Reference environment**:

- CPU: Intel i7-10700K (8 cores / 16 threads, 3.8GHz)
- RAM: 32GB DDR4
- OS: Ubuntu 22.04 / Windows 11
- Python: 3.12.x

**Baseline artifact note**:
`benchmarks/baseline.json` is environment-specific. If platform or Python version changes, refresh the baseline from
`var/benchmarks/benchmark_results.json` and re-run RUN-32 in [05_RUNBOOK_REGISTRY.md](../reference/05_RUNBOOK_REGISTRY.md).
The compare step skips when platform or Python version mismatches.

**Targeted performance improvements**:

| Feature                 | Speedup | ADR     | Test method                        |
| ----------------------- | ------- | ------- | ---------------------------------- |
| Progressive compilation | 3x      | ADR-013 | bench_compilation_speedup()        |
| Signature cache         | 20x     | B-1     | bench_signature_cache_speedup()    |
| Async concurrency       | 2x      | ADR-010 | bench_async_speedup()              |
| pyrsistent optimization | 1.5x    | ADR-001 | test_immutable_memory_efficiency() |

---

## Test Environment Requirements

### Python Versions

- **Primary test version**: Python 3.6.x (compatibility baseline)
- **Comparison version**: Python 3.12.x
- **Compatibility tests**: CI matrix SSOT in `tox.ini` (Python 3.6-3.13)

### Dependency Versions

```toml
[tool.poetry.dev-dependencies]
pytest = "^7.4.0"
pytest-benchmark = ">=3.4"
pytest-asyncio = "^0.21.0"
memory-profiler = "^0.61.0"
psutil = "^5.9.0"
```

Note: For Python 3.6, cap `pytest-benchmark < 4.0` and `pytest-asyncio < 0.21`.

### Hardware Requirements

**Minimum**:

- CPU: 4 cores @ 2.5GHz
- RAM: 8GB
- Disk: SSD

**Recommended** (CI environment):

- CPU: 8 cores @ 3.5GHz
- RAM: 16GB
- Disk: NVMe SSD

### System Configuration

```bash
# Disable CPU frequency scaling (stability)
sudo cpupower frequency-set --governor performance

# Disable Turbo Boost (reduce variance)
echo 1 | sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo

# Raise process priority
# RUN-30 (see runbook registry; prefix with nice -n -20 where supported)
```

---

## Core Performance Metrics

### Performance Targets

| Metric                      | Target                  | Measurement                  | Tolerance |
| --------------------------- | ----------------------- | ---------------------------- | --------- |
| First dependency resolution | <10ms                   | timeit                       | +/-15%    |
| Post-compilation resolution | <3ms                    | timeit                       | +/-10%    |
| Signature cache hit         | <0.5us                  | perf_counter                 | +/-20%    |
| Async concurrency (10 I/O)  | 2-3x speedup            | asyncio.gather vs sequential | +/-15%    |
| Memory usage                | <5MB (100 dependencies) | memory_profiler              | +/-20%    |
| Cycle detection             | <5ms (100 nodes)        | timeit                       | +/-15%    |

### Tolerance Notes

- **+/-10%**: stable features (post-compilation resolution)
- **+/-15%**: general features (first resolution, async)
- **+/-20%**: environment-sensitive (signature cache, memory)

---

## ADR Budget Targets - SSOT

These targets are centralized from ADRs. Each ADR lists which budgets apply; validation and cross-ADR comparisons live here.

### ADR-001: Core Data Structure Immutability

| Operation             | Fast Path Target                              | Fallback Target                               | Scenario                            |
| --------------------- | --------------------------------------------: | --------------------------------------------: | ----------------------------------- |
| Registry build        | 100 dependencies < 100ms                      | 100 dependencies < 200ms                      | Startup                             |
| DependencyGraph build | 100 nodes < 50ms                              | 100 nodes < 100ms                             | Startup                             |
| ExecutionPlan lookup  | 1M ops < 100ms                                | 1M ops < 250ms                                | Runtime                             |
| Memory overhead       | 1000 dependencies < 10MB                      | 1000 dependencies < 15MB                      | Steady state                        |
| GC pressure           | P99 < 10ms                                    | P99 < 20ms                                    | 1000 updates + 100K reads           |
| Version retention     | <= 1 retained after GC (no active references) | <= 1 retained after GC (no active references) | 100 generations, release all scopes |

### ADR-002: Five-Layer Effect Architecture

| Operation               | Target      | Scenario                          |
| ----------------------- | ----------: | --------------------------------- |
| Layer 0-2 composition   | 1M ops < 1s | Pure composition, no I/O          |
| Layer boundary overhead | < 5%        | Effect -> Computation -> Injector |
| Cross-layer consistency | 100%        | Same semantics across layers      |

### ADR-003: Core Effect Type Standardization

| Operation                  | Target        | Scenario                                      |
| -------------------------- | ------------: | --------------------------------------------- |
| Effect map/flat_map chain  | 1M ops < 1s   | Pure functions, single-threaded                 |
| Computation wrapper access | < 5% overhead | Metadata read path vs direct attribute access |
| Result map/flat_map        | 1M ops < 0.6s | Success path, no exceptions                   |

### ADR-004: Injector.run Return Semantics

| Operation             | Target        | Scenario                                       |
| --------------------- | ------------: | ---------------------------------------------- |
| Injector.run overhead | < 50 us       | Single dependency, warm cache, singleton scope |
| Result wrapping       | < 5% overhead | Success path vs direct provider call           |
| Exception path        | < 1 ms        | Misconfiguration at startup                    |

### ADR-005: Scope Lifecycle Abstraction

| Operation                | Target        | Scenario                         |
| ------------------------ | ------------: | -------------------------------- |
| Singleton get            | 1M ops < 0.5s | Warm cache reads                 |
| Request scope enter/exit | < 50 us       | contextvars set/reset            |
| Scope write path         | < 20 us       | 1k dependencies, map replacement |

### ADR-006: Constructor Injection Strategy

| Operation             | Target     | Scenario                                  |
| --------------------- | ---------: | ----------------------------------------- |
| Provider registration | < 1 ms     | Signature capture per provider            |
| Resolution overhead   | < 50 us    | Single dependency, warm cache             |
| Reflection usage      | 0 per call | Signature inspection only at registration |

### ADR-007: Framework Exceptions Taxonomy

| Operation         | Target   | Scenario                        |
| ----------------- | -------: | ------------------------------- |
| Error creation    | < 50 us  | Simple error with small context |
| Context merge     | < 20 us  | <= 8 keys merge                 |
| Structured encode | < 100 us | Safe serialization for logging  |

### ADR-008: Backports Integration

| Operation                | Target  | Scenario                         |
| ------------------------ | ------: | -------------------------------- |
| Backport import overhead | < 5 ms  | Cold import, Python 3.6          |
| Stdlib path overhead     | 0       | No wrapper cost on modern Python |
| Feature detection        | < 50 us | entry_points signature check     |

### ADR-009: Type Variable Management

| Operation                | Target    | Scenario                     |
| ------------------------ | --------: | ---------------------------- |
| TypeVar registry import  | <= 1 ms   | CPython 3.12, warm process   |
| Static type check (core) | <= 60 s   | RUN-90 on CI baseline |
| Static type check memory | <= 1.0 GB | RUN-90 on CI baseline |

### ADR-010: Async Injector Architecture

| Operation               | Target            | Scenario                           |
| ----------------------- | ----------------: | ---------------------------------- |
| AsyncInjector overhead  | < 10% vs sync     | Sync-only providers, warm cache    |
| to_thread shim          | < 1 ms scheduling | Single call with executor reuse    |
| resolve_all determinism | Stable ordering   | 100 dependencies, mixed async/sync |

### ADR-011: Observability Strategy

| Operation         | Target  | Scenario                      |
| ----------------- | ------: | ----------------------------- |
| Disabled overhead | < 2%    | Hooks registered but no sinks |
| Event emission    | < 10 us | Small payload, single hook    |
| Encoding failures | 0%      | Encoder must never raise      |

### ADR-012: Thread Safety Strategy

| Operation          | Target  | Scenario                           |
| ------------------ | ------: | ---------------------------------- |
| Read path overhead | < 5%    | ThreadSafeInjector vs Injector     |
| Scope write path   | < 20 us | 1k dependencies, warm cache        |
| Contention impact  | < 10%   | 4 threads contending on same Scope |

### ADR-013: Progressive Execution Plan Compilation

| Operation           | Target          | Scenario                    |
| ------------------- | --------------: | --------------------------- |
| Plan lookup         | 1M ops < 100 ms | Warm cache, stable versions |
| Incremental compile | < 10 ms         | Single provider change      |
| Full compile        | < 100 ms        | 100 dependencies            |

### ADR-014: Synchronous Parallel Dependency Resolution

| Operation                | Target    | Scenario                          |
| ------------------------ | --------: | --------------------------------- |
| Sync resolution overhead | 0% change | Default path remains unchanged    |
| Deterministic ordering   | 100%      | Same plan produces same order     |
| Migration cost           | < 1 day   | Move to AsyncInjector when needed |

### ADR-015: Optional OpenTelemetry Integration

| Operation             | Target   | Scenario                         |
| --------------------- | -------: | -------------------------------- |
| Disabled overhead     | 0%       | Plugin not registered            |
| Span creation         | < 100 us | Single event, minimal attributes |
| Attribute cardinality | Low      | Avoid high-cardinality fields    |

### ADR-016: Cross-Injector Global Cache Strategy

| Operation     | Target  | Scenario                   |
| ------------- | ------: | -------------------------- |
| Cache lookup  | < 10 us | Warm cache, local TTLCache |
| Cache set     | < 20 us | Warm cache, local TTLCache |
| Memory growth | Bounded | TTL/LRU eviction enabled   |

### ADR-017: Higher-Kinded Types Simulation

| Operation             | Target | Scenario                             |
| --------------------- | -----: | ------------------------------------ |
| Runtime overhead      | 0      | Type-level only; no runtime wrappers |
| Allocation overhead   | 0      | No extra objects introduced          |
| Type checker friction | Low    | Works with mypy/pyright defaults     |

### ADR-018: Dependency Graph Export Format

| Operation            | Target  | Scenario               |
| -------------------- | ------: | ---------------------- |
| Mermaid export       | < 50 ms | 1k nodes, 2k edges     |
| JSON export          | < 50 ms | 1k nodes, 2k edges     |
| Deterministic output | 100%    | Same graph across runs |

### ADR-020: Enterprise Architecture and Ecosystem Layout

| Operation               | Target     | Scenario                              |
| ----------------------- | ---------: | ------------------------------------- |
| Core import time        | < 200 ms   | Warm import, no extensions            |
| Optional extension load | < 300 ms   | Plugin import path, cached            |
| Dependency drift        | 0 breaking | Extensions declare core compatibility |

### ADR-021: Configuration Adapter and Syntax Sugar Specification

| Operation        | Target  | Scenario                       |
| ---------------- | ------: | ------------------------------ |
| Config parse     | < 50 ms | 2 MB config (TOML/JSON)        |
| Validation       | < 50 ms | Pydantic v1/marshmallow schema |
| Mapping to di_effect_compat.attrs | < 10 ms | 1000 fields                    |

### ADR-022: Operator Overloading and Algebraic Laws Specification

| Operation         | Target              | Scenario                 |
| ----------------- | ------------------: | ------------------------ |
| Operator dispatch | 0 extra allocations | Alias to existing method |
| Operator overhead | < 5%                | Compared to method call  |
| Law conformance   | 100%                | Property tests for laws  |

### ADR-023: Result Type Definition

| Operation           | Target    | Scenario                          |
| ------------------- | --------: | --------------------------------- |
| map (Success)       | <= 0.6 us | CPython 3.12, warm process        |
| map (Failure)       | <= 0.2 us | CPython 3.12, warm process        |
| flat_map (Success)  | <= 0.9 us | CPython 3.12, warm process        |
| fold                | <= 0.4 us | CPython 3.12, warm process        |
| sequence(100 items) | <= 30 us  | 100 Success results, CPython 3.12 |
| safe.attempt        | <= 2.5 us | CPython 3.12, warm process        |

### ADR-024: Optional Result Combinator Extensions

| Operation               | Target | Baseline            | Notes                           |
| ----------------------- | ------ | ------------------- | ------------------------------- |
| map_or (Success)        | <= 2x  | core map            | Extension-only; Success path    |
| map_or (Failure)        | O(1)   | core Failure        | No allocations                  |
| map_or_else (Success)   | <= 2x  | core map            | Extension-only; Success path    |
| apply (Success/Success) | <= 2x  | flat_map + map      | Extension-only; Success path    |
| zip (Success/Success)   | <= 2x  | flat_map + map      | Extension-only; Success path    |
| swap                    | O(1)   | Result core         | No metadata copies beyond merge |
| ensure (Success/Fail)   | <= 1x  | predicate + Failure | Extension-only                  |

### ADR-025: Optional Dependency Resolution Policy

| Operation              | Target        | Scenario                        |
| ---------------------- | ------------: | ------------------------------- |
| Optional import check  | < 200 us      | Cold import, missing dependency |
| Proxy attribute access | < 5% overhead | Lazy proxy vs direct object     |
| Missing-dep failure    | Deterministic | Same error across runs          |

### ADR-026: Serde Serialization Strategy

| Operation            | Target        | Scenario                   |
| -------------------- | ------------: | -------------------------- |
| Safe JSON encode     | < 50 ms       | 1 MB payload, nested dicts |
| Cycle detection      | < 5% overhead | Typical object graphs      |
| Deterministic output | 100%          | Same input across runs     |

### ADR-027: Hook Contracts and Event Taxonomy

| Operation           | Target  | Scenario                        |
| ------------------- | ------: | ------------------------------- |
| Hook emission       | < 10 us | Single hook, small payload      |
| Hook failure impact | 0%      | Plugin exception must not raise |

### ADR-028: Exception vs Result Error Channel Policy

| Operation               | Target | Scenario                  |
| ----------------------- | -----: | ------------------------- |
| Boundary conversion     | < 3 us | Safe API capture per call |
| Exception path overhead | < 1 ms | Startup misconfiguration  |

### ADR-029: MapBackend Strategy and Diagnostics

| Operation                  | Fast Path Target | Fallback Target | Scenario        |
| -------------------------- | ---------------: | --------------: | --------------- |
| MapBackend.set (size=1000) | <= 0.01 ms       | <= 0.02 ms      | Hot update      |
| MapBackend.get (size=1000) | <= 0.002 ms      | <= 0.01 ms      | Hot lookup      |
| Backend selection          | <= 1 ms          | <= 1 ms         | Process startup |

### ADR-030: Dependency Key Identity Policy

| Operation        | Target    | Scenario                        |
| ---------------- | --------: | ------------------------------- |
| Key creation     | <= 1 us   | TypeKey or NameKey construction |
| Key equality     | <= 0.2 us | Hot path cache lookup           |
| Canonical string | <= 5 us   | Error or export formatting      |

### ADR-031: No-Facade Field Capability Absorption

| Operation                   | Target   | Scenario                      |
| --------------------------- | -------: | ----------------------------- |
| NameKey creation            | <= 1 us  | NameKey or Path normalization |
| Graph edge add              | <= 10 us | Warm graph, small edge set    |
| Convenience helper overhead | < 5%     | Thin wrapper over core APIs   |

### ADR-032: Compatibility Package Boundary

| Operation              | Target  | Scenario                    |
| ---------------------- | ------: | --------------------------- |
| Compat import overhead | < 5 ms  | Cold import on Python 3.6   |
| Backend selection      | <= 1 ms | Process startup             |
| Stdlib path overhead   | 0       | No wrapper on modern Python |

### ADR-033: Dependency Cycle Policy

| Operation        | Target  | Scenario            |
| ---------------- | ------: | ------------------- |
| Cycle detection  | < 10 ms | 1k nodes, 2k edges  |
| Lazy guard check | < 1 us  | Hot resolution path |

### ADR-034: Pipeline DSL Extension Contract

| Operation    | Target        | Scenario                 |
| ------------ | ------------: | ------------------------ |
| Spec build   | < 2 ms        | 100 steps, warm process  |
| Export order | Deterministic | Same spec, same output   |
| Compile      | < 10 ms       | 100 steps to Computation |

### ADR-035: Orchestration Adapter Contract

| Operation                     | Target  | Scenario                |
| ----------------------------- | ------: | ----------------------- |
| Spec export                   | < 20 ms | 100 steps, warm process |
| Deterministic export ordering | Stable  | Same spec, same output  |

---

## Test 1: Progressive Compilation Speedup

### Goal

Validate ADR-013 target: "3x speedup after first execution."

### Test Code

```python
# benchmarks/test_compilation.py
from typing import Any

import pytest

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result

class Database:
    pass

class Cache:
    def __init__(self, db: Inject[Database]) -> None:
        self.db = db

class Logger:
    pass

class UserRepository:
    def __init__(
        self,
        db: Inject[Database],
        cache: Inject[Cache],
        logger: Inject[Logger],
    ) -> None:
        self.db = db
        self.cache = cache
        self.logger = logger

class OrderRepository:
    def __init__(self, db: Inject[Database], cache: Inject[Cache]) -> None:
        self.db = db
        self.cache = cache

class UserService:
    def __init__(self, repo: Inject[UserRepository], logger: Inject[Logger]) -> None:
        self.repo = repo
        self.logger = logger

class OrderService:
    def __init__(self, repo: Inject[OrderRepository], logger: Inject[Logger]) -> None:
        self.repo = repo
        self.logger = logger

class NotificationService:
    def __init__(self, user_svc: Inject[UserService], logger: Inject[Logger]) -> None:
        self.user_svc = user_svc
        self.logger = logger

class PaymentService:
    def __init__(self, order_svc: Inject[OrderService], logger: Inject[Logger]) -> None:
        self.order_svc = order_svc
        self.logger = logger

class CheckoutHandler:
    def __init__(
        self,
        user_svc: Inject[UserService],
        order_svc: Inject[OrderService],
        payment_svc: Inject[PaymentService],
        notification_svc: Inject[NotificationService],
    ):
        self.user_svc = user_svc
        self.order_svc = order_svc
        self.payment_svc = payment_svc
        self.notification_svc = notification_svc

def register_graph(injector: Injector) -> None:
    injector.register(Database)
    injector.register(Cache)
    injector.register(Logger)
    injector.register(UserRepository)
    injector.register(OrderRepository)
    injector.register(UserService)
    injector.register(OrderService)
    injector.register(NotificationService)
    injector.register(PaymentService)
    injector.register(CheckoutHandler)

@pytest.fixture
def complex_graph() -> Any:
    """Create a representative dependency graph for compilation tests."""
    def handler(checkout: Inject[CheckoutHandler]) -> Result[Exception, CheckoutHandler]:
        return Result.success(checkout)
    return handler
```

Continued (benchmark function):

```python
from typing import Any
import statistics
import time

from benchmarks.results import BenchmarkResult
from di_effect_core.injector.core import Injector
from di_effect_core.computation.core import Computation

def bench_compilation_speedup(complex_graph: Any) -> BenchmarkResult:
    """Validate compilation speedup target (3x)."""
    # Pass 1: cold start (compile + execute)
    times_cold = []
    for _ in range(100):
        fresh_injector = Injector() # new instance, no cache
        register_graph(fresh_injector)
        cold_comp = Computation.from_function(complex_graph)
        start = time.perf_counter()
        fresh_injector.run(cold_comp)
        times_cold.append(time.perf_counter() - start)

    t_cold = statistics.median(times_cold)

    # Pass 2+: warm start (compiled plan)
    injector = Injector()
    register_graph(injector)
    comp = Computation.from_function(complex_graph)
    injector.run(comp) # warm compile
    times_hot = []
    for _ in range(100):
        start = time.perf_counter()
        injector.run(comp) # reuse compiled plan
        times_hot.append(time.perf_counter() - start)

    t_hot = statistics.median(times_hot)
    speedup = t_cold / t_hot

    # ADR-011: return a result object
    return BenchmarkResult(
        test_name='compilation_speedup',
        speedup=speedup,
        baseline_ms=t_cold * 1000,
        optimized_ms=t_hot * 1000,
        iterations=len(times_hot),
        metadata={
            'target_min': 2.8,
            'target_max': 5.0,
            'graph_size': 'complex',
        },
    )

def test_compilation_speedup_passes(complex_graph: Any) -> Any:
    """Validate compilation speedup target."""
    result = bench_compilation_speedup(complex_graph)

    # Verify speedup
    assert result.speedup >= 2.8, (
        f"Compilation speedup below target: {result.speedup:.2f}x < 2.8x"
    )
    assert result.speedup <= 5.0, (
        f"Speedup too high: {result.speedup:.2f}x > 5.0x"
    )

def test_compilation_plan_reuse(complex_graph: Any) -> Any:
    """Verify compiled plan reuse via public diagnostics."""
    injector = Injector()
    register_graph(injector)
    comp = Computation.from_function(complex_graph)

    # First run generates plan
    injector.run(comp)
    # Second run should hit cache
    injector.run(comp)

    stats = injector.plan_cache_stats()
    assert stats['entries'] >= 1, 'Compiled plan not cached'
    assert stats['hits'] >= 1, 'Plan cache hit not observed'

def test_compilation_invalidation() -> Any:
    """Verify plan invalidation when registry changes."""
    injector = Injector()

    class ServiceA:
        pass

    injector.register(ServiceA, lambda: ServiceA())
    comp = Computation.from_pure(ServiceA)
    injector.run(comp)
    stats_before = injector.plan_cache_stats()

    class ServiceB:
        pass

    injector.register(ServiceB, lambda: ServiceB())
    injector.run(comp)
    stats_after = injector.plan_cache_stats()
    assert stats_after['misses'] > stats_before['misses'], 'Plan invalidation not observed'
```

### Acceptance Criteria

- Speedup >= 2.8x (target 3x, -10% tolerance)
- Speedup <= 5.0x (guard against test errors)
- Compiled plan cached and reused correctly
- Plan invalidates correctly on registry changes

### Failure Handling

If the test fails, check:

1. Whether `Injector.plan_cache_stats()` shows cache hits for repeated runs (stable keying)
2. Whether `ExecutionPlan.is_valid()` version checks are correct
3. Whether background processes are interfering

---

## Test 2: Signature Cache Speedup

### Goal

Validate target B-1: "20x speedup from signature caching."

### Test Code

```python
# benchmarks/test_signature_cache.py
from typing import Any
import inspect
import statistics
import time

from benchmarks.results import BenchmarkResult
from di_effect_compat.cache import cache

def complex_function(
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
    """Test function with a complex signature."""
    return {'a': a, 'b': b}

def bench_signature_cache_speedup() -> BenchmarkResult:
    """Validate signature cache target (20x)."""
    # Warm cache (exclude first-call overhead)
    get_signature_with_cache(complex_function)

    # Measure no-cache performance
    times_no_cache = []
    for _ in range(1000):
        start = time.perf_counter()
        get_signature_no_cache(complex_function)
        times_no_cache.append(time.perf_counter() - start)
    t_no_cache = statistics.median(times_no_cache)

    # Measure cached performance
    times_with_cache = []
    for _ in range(1000):
        start = time.perf_counter()
        get_signature_with_cache(complex_function)
        times_with_cache.append(time.perf_counter() - start)
    t_with_cache = statistics.median(times_with_cache)

    speedup = t_no_cache / t_with_cache

    return BenchmarkResult(
        test_name='cache_speedup',
        speedup=speedup,
        baseline_ms=t_no_cache * 1000,
        optimized_ms=t_with_cache * 1000,
        iterations=1000,
        metadata={'target': 18.0}
    )

# No-cache version
def get_signature_no_cache(fn: Any) -> Any:
    return inspect.signature(fn)

# Cached version
@cache
def get_signature_with_cache(fn: Any) -> Any:
    return inspect.signature(fn)

def test_cache_speedup_passes() -> Any:
    """Validate signature cache speedup target."""
    result = bench_signature_cache_speedup()
    assert result.speedup >= 18, (
        f"Signature cache speedup below target: {result.speedup:.1f}x < 18x"
    )

def test_signature_cache_memory_overhead() -> Any:
    """Validate cache memory overhead is acceptable."""
    @cache
    def cached_sig(fn: Any) -> Any:
        return inspect.signature(fn)

    # Cache 100 functions
    functions = [
        lambda **kwargs: None
        for _ in range(100)
    ]

    for fn in functions:
        cached_sig(fn)

    # Verify cache info
    info = cached_sig.cache_info()
    assert info.hits > 0, 'Cache never hit'
    assert info.misses == 100, f"Unexpected miss count: {info.misses}"

    # Estimate memory overhead (~1KB per Signature)
    estimated_memory = info.currsize * 1024 # bytes
    assert estimated_memory < 200 * 1024, f"Cache memory too high: {estimated_memory/1024:.1f}KB"
```

### Acceptance Criteria

- Speedup >= 18x (target 20x, -10% tolerance)
- Cache hit rate = 100% on repeated calls
- Memory overhead < 200KB (100 functions)

---

## Test 3: Async Concurrency Speedup

### Goal

Validate ADR-010 target: "2-3x speedup in async I/O scenarios."

### Test Code

```python
# benchmarks/test_async_concurrency.py
from typing import Any
import asyncio
import time

import pytest

from benchmarks.results import BenchmarkResult

@pytest.fixture
def async_di() -> Any:
    """Async DI instance."""
    from di_effect_core.injector.asyncio import AsyncInjector
    return AsyncInjector()

async def mock_io_operation(delay: float = 0.1) -> Any:
    """Mock I/O operation (100ms delay)."""
    await asyncio.sleep(delay)
    return f"result_{delay}"

async def bench_async_speedup() -> BenchmarkResult:
    """Validate async concurrency target (2x for 10 I/O ops)."""
    io_count = 10
    io_delay = 0.1 # 100ms each

    # Sequential (baseline)
    start = time.perf_counter()
    results_sequential = []
    for i in range(io_count):
        result = await mock_io_operation(io_delay)
        results_sequential.append(result)
    t_sequential = time.perf_counter() - start

    # Concurrent (asyncio.gather)
    start = time.perf_counter()
    tasks = [mock_io_operation(io_delay) for _ in range(io_count)]
    results_concurrent = await asyncio.gather(*tasks)
    t_concurrent = time.perf_counter() - start

    speedup = t_sequential / t_concurrent

    # Validate correctness
    assert len(results_concurrent) == io_count

    return BenchmarkResult(
        test_name='async_speedup',
        speedup=speedup,
        baseline_ms=t_sequential * 1000,
        optimized_ms=t_concurrent * 1000,
        iterations=io_count,
        metadata={'target_min': 2.0, 'target_max': 15.0}
    )

def test_async_speedup_validation() -> Any:
    """Validate async speedup target."""
    import asyncio
    def run_async(coro):
        if hasattr(asyncio, 'run'):
            return asyncio.run(coro)
        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(coro)
        finally:
            loop.close()
    result = run_async(bench_async_speedup())
    assert result.speedup >= 2.0, f"Below target: {result.speedup:.2f}x < 2.0x"
    assert result.speedup <= 15, f"Suspiciously high: {result.speedup:.2f}x > 15x"
```

Continued (AsyncInjector gather):

```python
import asyncio
import time
from typing import Any

import pytest

class AsyncService:
    pass

@pytest.mark.asyncio
async def test_async_injector_gather() -> Any:
    """Verify AsyncInjector uses asyncio.gather for concurrency."""
    from di_effect_core.injector.asyncio import AsyncInjector

    call_times = []

    async def create_async_service() -> AsyncService:
        call_times.append(time.perf_counter())
        await asyncio.sleep(0.05) # 50ms
        return AsyncService()

    async_injector = AsyncInjector()
    async_injector.register(AsyncService, create_async_service)

    # Resolve 3 instances concurrently
    start = time.perf_counter()
    tasks = [async_injector.resolve(AsyncService) for _ in range(3)]
    await asyncio.gather(*tasks)
    t_total = time.perf_counter() - start

    # 3 * 50ms should finish in ~50ms, not ~150ms
    assert t_total < 0.15, f"Not concurrent: {t_total*1000:.0f}ms ~ 150ms (sequential)"
    assert t_total > 0.045, f"Time too short: {t_total*1000:.0f}ms < 45ms"

    # Verify near-simultaneous start
    time_diffs = [call_times[i+1] - call_times[i] for i in range(len(call_times)-1)]
    max_diff = max(time_diffs)
    assert max_diff < 0.01, f"Not simultaneous: max diff={max_diff*1000:.1f}ms"
```

### Acceptance Criteria

- Speedup >= 2x for 10 I/O ops
- AsyncInjector uses asyncio.gather correctly
- Concurrent tasks start within 10ms of each other

---

## Test 4: Memory Usage Optimization

### Goal

Validate ADR-001 pyrsistent immutability memory optimization.

### Test Code

```python
# benchmarks/test_memory.py
from typing import Any
import sys
from memory_profiler import profile
from pyrsistent import pmap

@profile
def test_immutable_memory_efficiency() -> Any:
    """Validate pyrsistent memory efficiency."""

    # Build large immutable map (1000 dependencies)
    registry = pmap()
    for i in range(1000):
        registry = registry.set(f"dep_{i}", {'type': f"Type{i}", 'scope': 'singleton'})

    # Create derived version (structural sharing)
    registry_v2 = registry.set('dep_new', {'type': 'NewType', 'scope': 'transient'})

    # Estimate memory (structural sharing should reduce overhead)
    size_v1 = sys.getsizeof(registry)
    size_v2 = sys.getsizeof(registry_v2)

    # Incremental size should be far smaller than full copy
    incremental = size_v2 - size_v1

    # Return data instead of printing
    return {
        'registry_size_kb': size_v1 / 1024,
        'incremental_bytes': incremental,
        'passed': incremental < 1024
    }

def test_dependency_graph_memory() -> Any:
    """Validate memory increase < 5MB for 100 dependencies."""
    from di_effect_core.injector.core import Injector
    import psutil
    import os

    process = psutil.Process(os.getpid())
    mem_before = process.memory_info().rss / 1024 / 1024 # MB

    injector = Injector()

    # Register 100 dependencies
    for i in range(100):
        class DynamicService:
            pass

        injector.register(DynamicService, name=f"service_{i}")

    mem_after = process.memory_info().rss / 1024 / 1024 # MB
    mem_increase = mem_after - mem_before

    return {
        'memory_increase_mb': mem_increase,
        'passed': mem_increase < 5.0
    }
```

### Acceptance Criteria

- pyrsistent structural sharing incremental size < 1KB
- Memory increase < 5MB for 100 dependencies
- No memory leaks

---

## Test 5: Dependency Resolution Performance

### Goal

Validate dependency graph resolution time complexity and absolute performance.

### Test Code

```python
# benchmarks/test_resolution.py
from typing import Any
import time
import statistics

def test_dependency_resolution_latency() -> Any:
    """Validate first dependency resolution < 10ms."""
    from di_effect_core.injector.core import Injector
    from di_effect_core.markers.injection import Inject

    class Database:
        pass

    class Cache:
        def __init__(self, db: Inject[Database]) -> None:
            self.db = db

    class Service:
        def __init__(self, db: Inject[Database], cache: Inject[Cache]) -> None:
            self.db = db
            self.cache = cache

    def build_injector() -> Injector:
        injector = Injector()
        injector.register(Database)
        injector.register(Cache)
        injector.register(Service)
        return injector

    # Measure resolution latency
    times = []
    for _ in range(100):
        fresh_injector = build_injector()
        start = time.perf_counter()
        fresh_injector.resolve(Service)
        times.append(time.perf_counter() - start)

    latency = statistics.median(times)

    return {
        'latency_ms': latency * 1000,
        'passed': latency < 0.010
    }

def test_circular_dependency_detection() -> Any:
    """Validate cycle detection < 5ms (100-node graph)."""
    try:
        import networkx as nx
    except ImportError:
        return {
            'skipped': True,
            'reason': 'networkx optional'
        }

    # Build a 100-node cycle graph
    graph = nx.cycle_graph(100)

    start = time.perf_counter()

    # Detect cycle (via topological sort)
    try:
        list(nx.topological_sort(graph))
        detected = False
    except nx.NetworkXError:
        detected = True

    t_detection = time.perf_counter() - start

    return {
        'detection_time_ms': t_detection * 1000,
        'detected': detected,
        'passed': detected and t_detection < 0.005
    }
```

### Acceptance Criteria

- First resolution latency < 10ms
- Cycle detection < 5ms (100 nodes)
- Time complexity O(V+E)

---

## Benchmark Tools and Scaffolding

### pytest Configuration

```toml
# pyproject.toml
[tool.pytest.ini_options]
minversion = "7.0"
testpaths = ["benchmarks"]
python_files = "test_*.py"
python_classes = "Test*"
python_functions = "test_*"
markers = [
 "benchmark: Performance benchmark tests",
 "slow: Slow tests (>1s)",
]
addopts = """
 --strict-markers
 --benchmark-only
 --benchmark-min-rounds=10
 --benchmark-warmup=on
"""
```

Note: RUN-30 in [05_RUNBOOK_REGISTRY.md](../reference/05_RUNBOOK_REGISTRY.md) is the canonical runner.
Use RUN-31 for a smoke harness under `benchmarks/`. When clearing addopts (`-o addopts=`), keep `--benchmark-storage=var/benchmarks` explicit and use `python -B` to avoid root `__pycache__` (RUN-31 does).

### Utility Functions

```python
# benchmarks/utils.py
import time
import statistics
from typing import Callable

def benchmark(func: Callable, *args, rounds: int = 100, warmup: int = 10) -> float:
    """Run a benchmark and return median time (seconds)."""

    # Warmup
    for _ in range(warmup):
        func(*args)

    # Measure
    times = []
    for _ in range(rounds):
        start = time.perf_counter()
        func(*args)
        times.append(time.perf_counter() - start)

    return statistics.median(times)

def assert_speedup(
    baseline: float,
    optimized: float,
    target: float,
    tolerance: float = 0.1,
    name: str = 'optimization'
) -> None:
    """Assert speedup meets target."""
    speedup = baseline / optimized
    min_speedup = target * (1 - tolerance)
    max_speedup = target * (1 + tolerance) * 2 # allow up to 2x over target

    assert speedup >= min_speedup, (
        f"{name} speedup below target: {speedup:.2f}x < {min_speedup:.2f}x "
        f"(baseline={baseline*1000:.2f}ms, optimized={optimized*1000:.2f}ms)"
    )

    assert speedup <= max_speedup, (
        f"{name} speedup too high: {speedup:.2f}x > {max_speedup:.2f}x "
        f"(possible test error)"
    )
```

---

## CI Integration Plan

### GitHub Actions Configuration

```text
# .github/workflows/benchmark.yml
name: Performance Benchmarks

on:
 pull_request:
 branches: [ master ]
 schedule:
 - cron: '0 2 * * *' # run daily at 2AM

jobs:
 benchmark:
 runs-on: ubuntu-latest

 steps:
 - uses: actions/checkout@v3

 - name: Set up Python
 uses: actions/setup-python@v4
 with:
 python-version: '3.12'

 - name: Install dependencies
 run: |
 ENV-08
 ENV-09

 - name: Configure system for benchmarks
 run: |
 # Disable CPU frequency scaling
 echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

 # Raise process priority
 sudo renice -n -20 -p $$

 - name: Run benchmarks
 run: |
 RUN-30 # see runbook registry for canonical command
# Optional smoke: RUN-31 (see runbook registry)
# Storage defaults to var/benchmarks via pyproject config; `.benchmarks` overrides are normalized.
# If addopts is cleared, keep --benchmark-storage=var/benchmarks explicit and use python -B (RUN-31 does).

 - name: Upload results
 uses: actions/upload-artifact@v3
 with:
 name: benchmark-results
 path: var/benchmarks/benchmark_results.json

 - name: Compare with baseline
 run: |
 RUN-32 # see runbook registry for canonical command

 - name: Comment PR
 if: github.event_name == 'pull_request'
 uses: actions/github-script@v6
 with:
 script: |
 const results = require('./var/benchmarks/benchmark_results.json');
 const comment = formatBenchmarkComment(results);
 github.rest.issues.createComment({
 issue_number: context.issue.number,
 owner: context.repo.owner,
 repo: context.repo.repo,
 body: comment
 });
```

### Regression Detection Script

```python
# RUN-32: compare_benchmarks.py
import json
import sys

def compare_benchmarks(current_file: str, baseline_file: str) -> dict:
    """Compare current and baseline performance, detect regressions."""

    with open(current_file) as f:
        current = json.load(f)

    with open(baseline_file) as f:
        baseline = json.load(f)

    regressions = []

    for bench in current['benchmarks']:
        name = bench['name']
        current_time = bench['stats']['median']

        # Find baseline
        baseline_bench = next(
            (b for b in baseline['benchmarks'] if b['name'] == name),
            None
        )

        if not baseline_bench:
            continue

        baseline_time = baseline_bench['stats']['median']
        regression = (current_time - baseline_time) / baseline_time

        # Regression threshold: 20% slower
        if regression > 0.20:
            regressions.append({
                'name': name,
                'baseline': baseline_time,
                'current': current_time,
                'regression': regression * 100
            })

    # Return result object; caller decides how to handle it
    return {
        'has_regression': len(regressions) > 0,
        'regressions': regressions,
        'total_benchmarks': len(current['benchmarks'])
    }

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--current', required=True)
    parser.add_argument('--baseline', required=True)
    parser.add_argument('--fail-on-regression', action='store_true')
    args = parser.parse_args()

    result = compare_benchmarks(args.current, args.baseline)

    if result['has_regression'] and args.fail_on_regression:
        sys.exit(1)
```

---

## Report Format

### Markdown Report - Illustrative Only

This sample is a format template. Numbers and dates below are placeholders until benchmarks are run.

```markdown
# DI+Effect Framework - Performance Report

**Test date**: 2026-01-22
**Environment**: Ubuntu 22.04, Python 3.12.x, Intel i7-10700K
**Version**: v1.0-alpha

---

## Core Metrics

| Test | Target | Actual | Status |
|------|--------|--------|--------|
| Progressive compilation | 3x | 3.2x | PASS |
| Signature cache | 20x | 21.5x | PASS |
| Async concurrency | 2x | 2.8x | PASS |
| Memory usage | <5MB | 3.2MB | PASS |
| First resolution latency | <10ms | 7.3ms | PASS |

**Overall assessment**: All targets met

---

## Detailed Results

### 1. Progressive Compilation

- Cold start: 9.8ms
- Hot start: 3.1ms
- Speedup: **3.2x** (target 3x)

### 2. Signature Cache

- No cache: 12.3us
- With cache: 0.57us
- Speedup: **21.5x** (target 20x)

### 3. Async Concurrency

- Sequential: 1003ms (10 I/O)
- Concurrent: 358ms
- Speedup: **2.8x** (target 2x)

### 4. Memory Usage

- 100 dependencies: **3.2MB** (target <5MB)
- pyrsistent incremental: 847B

### 5. Dependency Resolution

- First resolution: **7.3ms** (target <10ms)
- Cycle detection: 3.1ms (100 nodes)

```

Continued (report template):

```markdown
---

## Performance Trends

[Chart: last 30 days performance trend]

## Raw Data

- JSON report: `var/benchmarks/benchmark_results.json` (generated artifact, not committed)
- Benchmark storage: `var/benchmarks` (pytest-benchmark output; `.benchmarks` overrides are normalized)
- Memory profile: `memory_profile.txt` (generated artifact, not committed)

Note: These artifacts are generated by CI runs and are not committed to the repo.

---

## Latest Local Benchmark Results

- **Run date**: 2026-01-27
- **Environment**: Windows 11, Python 3.13.2, CPU=20 cores
- **Runner**: RUN-30 in [05_RUNBOOK_REGISTRY.md](../reference/05_RUNBOOK_REGISTRY.md). Smoke: RUN-31 in [05_RUNBOOK_REGISTRY.md](../reference/05_RUNBOOK_REGISTRY.md) (uses `python -B` to avoid root `__pycache__` when addopts is cleared). Storage defaults to `var/benchmarks` via pyproject config; `.benchmarks` overrides are normalized.

| Test                    | Target  | Actual  | Status | Notes                                                             |
| ----------------------- | ------- | ------- | ------ | ----------------------------------------------------------------- |
| Progressive compilation | >= 2.8x | 0.98x   | FAIL   | Investigate compiled plan speedups; overhead too small to measure |
| Signature cache         | >= 18x  | 136.0x  | PASS   | Cached signature lookup strong on this host                       |
| Async concurrency       | >= 2.0x | 10.47x  | PASS   | 10 tasks, 10ms delay                                              |
| Memory usage            | < 5MB   | 0.37MB  | PASS   | tracemalloc delta; incremental_bytes=0                            |
| First resolve latency   | < 10ms  | 0.041ms | PASS   | Median over 50 runs                                               |
| Cycle detection         | < 5ms   | 0.965ms | PASS   | graphlib fallback (networkx missing)                              |

**Action items**:

- Profile compilation hot path: compare `resolve_all` vs plan execution overhead.
- Consider pre-binding resolvers in ExecutionPlan to reduce per-run type checks.
- Re-evaluate speedup target if plan benefits are inherently limited by cached Computation.dep.

## Appendix: Performance Tuning Recommendations

### If compilation speedup < 2.8x

1. Verify `Injector.plan_cache_stats()` shows cache hits for repeated runs
2. Verify `ExecutionPlan` caching
3. Check for interfering background processes
4. Increase `lru_cache` maxsize

### If signature cache speedup < 18x

1. Verify `@cache` is applied correctly
2. Verify correct backport version is used
3. Test with more complex function signatures

### If async concurrency speedup < 2x

1. Verify `asyncio.gather` is used
2. Ensure I/O operations are truly async
3. Increase number of I/O operations (10 -> 20)

### If memory usage > 5MB

1. Check for memory leaks
2. Verify pyrsistent structural sharing usage
3. Use `memory_profiler` to inspect allocations

---

## ADR-011 Migration Notes

This v1.1 document is partially updated to follow ADR-011. **All new benchmark functions should follow the pattern below**:

```

### Correct Pattern

```python
from typing import Any
import json

from benchmarks.results import BenchmarkResult

TARGET = 1.0

def bench_xxx() -> BenchmarkResult:
    """Benchmark function: return a result object."""
    # collect timing samples and compute summary statistics
    baseline = 1.0
    optimized = 0.5
    speedup = baseline / optimized
    n = 100
    return BenchmarkResult(
        test_name='xxx',
        speedup=speedup,
        baseline_ms=baseline * 1000,
        optimized_ms=optimized * 1000,
        iterations=n
    )

def test_xxx_performance() -> Any:
    """Test function: validate performance target (no output)."""
    result = bench_xxx()
    assert result.speedup >= TARGET, f"Failed: {result.speedup:.2f}x"
    # Do not print; pytest will report pass/fail

def bench_yyy() -> BenchmarkResult:
    return bench_xxx()

def generate_report() -> Any:
    """Report generator: produce JSON report."""
    results = [bench_xxx(), bench_yyy()]
    with open('benchmark.json', 'w') as f:
        json.dump([r.to_dict() for r in results], f)
```

### Old Pattern - violates ADR-011

```python
from typing import Any
def bench_xxx() -> Any:
    """Direct print (legacy pre-ADR-011)."""
    # collect timing samples and compute summary statistics
    speedup = 1.0
    TARGET = 1.0
    # print(f"Speedup: {speedup:.2f}x") # violates ADR-011
    assert speedup >= TARGET
```

**Why the old pattern is bad**:
- Test output mixes with framework output and is hard to parse
- No structured reports (JSON/CI integration)
- print() is a side effect and complicates testing
- Users cannot control output format

**Migration status**:
- [x] Test 1 (compilation speedup) - updated to BenchmarkResult
- [x] Test 2 (signature cache) - updated to BenchmarkResult
- [x] Test 3 (async concurrency) - updated to BenchmarkResult
- [x] Test 4 (memory optimization) - returns dict
- [x] Test 5 (dependency resolution) - returns dict
- [x] CI regression script - returns result object

**Recommendation**: All benchmark functions should return data objects rather than printing.

---

## Version History

| Version | Date | Changes |
| ------- | ---------- | ------------------------------------------------------------------ |
| 1.5 | 2026-02-06 | Align benchmark commands with runbook + compare CLI |
| 1.4 | 2026-02-06 | Clarify pytest-benchmark smoke storage default |
| 1.3 | 2026-01-26 | Replace print summary example with data-return builder |
| 1.2 | 2026-01-26 | Clarify target framing and mark report template as illustrative |
| 1.1 | 2026-01-22 | Add ADR-011 support; define BenchmarkResult data class |
| 1.0 | 2026-01-22 | Initial version |


**Next step**: Run the first benchmark suite after Phase 1 completes (ADR-011 mode).

