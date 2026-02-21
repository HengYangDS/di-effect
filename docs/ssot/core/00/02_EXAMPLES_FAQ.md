# 00.02 - Examples and FAQ

- **Document Series**: 00 Overview (Part 2/2)
- **Previous**: [../00/01_QUICK_START.md](../00/01_QUICK_START.md)
- **Next**: [../01/01_LAYERS_DSL.md](../01/01_LAYERS_DSL.md) - Layers and DSL design
- **Reading Time**: 25 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-12
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## This Document Covers

- Section 6. End-to-end examples
- Section 7. Performance checks
- Section 8. FAQ
- Section 9. Next steps

______________________________________________________________________

## Target Audience

Developers who have finished the quick start and want real-world examples and common questions.

______________________________________________________________________

## Prerequisites

- Read [../00/01_QUICK_START.md](../00/01_QUICK_START.md)
- Understand basic DI and Effect concepts

**Note on output in examples**: These samples return or collect data objects rather than printing. In production:

- Use structured logging: `logger.info('event_name', **data.to_dict())`
- Or return framework data objects like `GraphStatistics`, `BenchmarkResult`
- See [ADR-011: Observability Strategy](../../adr/ADR-011-OBSERVABILITY_STRATEGY.md)

______________________________________________________________________

## 6. End-to-End Examples

Moved to [03_EXAMPLES_FAQ_APPENDIX.md](03_EXAMPLES_FAQ_APPENDIX.md).

______________________________________________________________________

## 7. Performance Characteristics

> **Section Goal**: Understand performance behavior and optimization guidance.

### 7.1 Benchmark Results

| Scenario                            | Performance        | Comparison                                |
| ----------------------------------- | ------------------ | ----------------------------------------- |
| DI resolution (not compiled)        | Baseline           | Baseline                                  |
| DI resolution (compiled, ADR-013)   | Faster             | Targets in`guides/perf/01_BENCHMARKS.md`  |
| Compilation overhead (one-time)     | Workload-dependent | Measure via`guides/perf/01_BENCHMARKS.md` |
| AsyncInjector concurrent resolution | Faster             | I/O overlap benefit                       |
| Effect.map chain (10 steps)         | In-memory          | Measure via`guides/perf/01_BENCHMARKS.md` |
| ThreadSafeInjector overhead         | Bounded            | Measure via`guides/perf/01_BENCHMARKS.md` |

### 7.2 Memory Usage

```text
Injector:
- Registry: O(N) entries (dependency count)
- DependencyGraph: O(N + E) nodes/edges (structural sharing via pyrsistent)
- Compilation cache: O(F) plans (function count)

Rule of thumb: memory is proportional to graph size and plan count; measure in your environment.
Targets and sample workloads live in `guides/perf/01_BENCHMARKS.md`.
```

### 7.3 Optimization Suggestions

1. **Use compilation**: enable `auto_compile=True` by default
1. **Choose scope wisely**:

- Database -> SINGLETON
- Request -> TRANSIENT
- RequestContext -> REQUEST
- TenantState -> SESSION

3. **AsyncInjector**: use `asyncio.gather` for I/O-bound workloads
1. **Avoid overusing DI**: simple functions do not need DI

______________________________________________________________________

## 8. FAQ

Moved to [03_EXAMPLES_FAQ_APPENDIX.md](03_EXAMPLES_FAQ_APPENDIX.md).

______________________________________________________________________

## 9. Next Steps

> **Section Goal**: Plan the learning path and ways to contribute.

### 9.1 Deepen Understanding

1. **Architecture**: Read [../01/01_LAYERS_DSL.md](../01/01_LAYERS_DSL.md) and [../01/02_CONCURRENCY_GRAPH.md](../01/02_CONCURRENCY_GRAPH.md)

- Five-layer architecture
- Three-tier concurrency model
- DependencyGraph algorithms

2. **Type system**: Read [../02/01_CORE_TYPES_SPEC.md](../02/01_CORE_TYPES_SPEC.md) and [../02/02_ADVANCED_TYPES.md](../02/02_ADVANCED_TYPES.md)

- Monad law validation
- Generic constraints
- Variance rules

3. **Implementation**: Read [../03/01_CORE_TYPES_IMPLEMENTATION.md](../03/01_CORE_TYPES_IMPLEMENTATION.md) + [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md) + [../03/03_UTILITIES.md](../03/03_UTILITIES.md)

- Core algorithms
- Optimization techniques
- Edge case handling

### 9.2 Implementation Guide

See [../05/01_IMPLEMENTATION_GUIDE.md](../05/01_IMPLEMENTATION_GUIDE.md):

**Phase 1 (1-2 weeks)**: Core DI + Effect

- Injector + Effect + Computation
- Basic dependency resolution
- Unit tests

**Phase 2 (2-3 weeks)**: Concurrency + compilation

- ThreadSafeInjector + AsyncInjector
- Progressive compilation
- Performance testing

**Phase 3 (1-2 weeks)**: Advanced features

- Lazy[T] + cycle detection
- Global cache
- Plugin system

### 9.3 Contribute

Development is in the `di-effect-core` repository. Clone the repo and enter it, then:

```bash
# Install dev dependencies
ENV-04

# Optional: editable core package
ENV-12

# Run tests
RUN-10 --pytest-args tests/

# Type checking
RUN-90
```

______________________________________________________________________

## Appendix A: ADR Quick Index

Moved to [03_EXAMPLES_FAQ_APPENDIX.md](03_EXAMPLES_FAQ_APPENDIX.md).

______________________________________________________________________

## Appendix B: Glossary

Moved to [03_EXAMPLES_FAQ_APPENDIX.md](03_EXAMPLES_FAQ_APPENDIX.md).
