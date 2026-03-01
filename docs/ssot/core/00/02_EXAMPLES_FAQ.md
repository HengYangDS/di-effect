# 00 Examples and FAQ

- **Document Series**: 00 Overview (Part 2/2)
- **Previous**: [00 Quick Start Guide](01_QUICK_START.md)
- **Next**: [01 Architecture Layers and DSL](../01/01_LAYERS_DSL.md) - Layers and DSL design
- **Reading Time**: 25 minutes
- **Status**: Complete
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Index](../README.md)

---

## This Document Covers

- Section 6. End-to-end examples
- Section 7. Performance checks
- Section 8. FAQ
- Section 9. Next steps

---

## Target Audience

Developers who have finished the quick start and want real-world examples and common questions.

---

## Prerequisites

- Read [00 Quick Start Guide](01_QUICK_START.md)
- Understand basic DI and Effect concepts

**Note on output in examples**: These samples return or collect data objects rather than printing.
In production:

- Use structured logging: `logger.info('event_name', **data.to_dict())`
- Or return framework data objects like `GraphStatistics`, `BenchmarkResult`
- See [ADR-011: Observability Strategy](../../adr/current/ADR-011-OBSERVABILITY_STRATEGY.md)

---

## End-to-End Examples

Moved to [00 Examples and FAQ Appendix](03_EXAMPLES_FAQ_APPENDIX.md).

---

## Performance Characteristics

> **Section Goal**: Understand performance behavior and optimization guidance.

### Benchmark Results

| Scenario                            | Performance        | Comparison                                 |
| ----------------------------------- | ------------------ | ------------------------------------------ |
| DI resolution (not compiled)        | Baseline           | Baseline                                   |
| DI resolution (compiled, ADR-013)   | Faster             | Targets in `guides/perf/01_BENCHMARKS.md`  |
| Compilation overhead (one-time)     | Workload-dependent | Measure via `guides/perf/01_BENCHMARKS.md` |
| AsyncInjector concurrent resolution | Faster             | I/O overlap benefit                        |
| Effect.map chain (10 steps)         | In-memory          | Measure via `guides/perf/01_BENCHMARKS.md` |
| ThreadSafeInjector overhead         | Bounded            | Measure via `guides/perf/01_BENCHMARKS.md` |

### Memory Usage

```text
Injector:
- Registry: O(N) entries (dependency count)
- DependencyGraph: O(N + E) nodes/edges (structural sharing via pyrsistent)
- Compilation cache: O(F) plans (function count)

Rule of thumb: memory is proportional to graph size and plan count; measure in your environment.
Targets and sample workloads live in `guides/perf/01_BENCHMARKS.md`.
```

### Optimization Suggestions

1. **Use compilation**: enable `auto_compile=True` by default
1. **Choose scope wisely**: Database -> SINGLETON; Request -> TRANSIENT; RequestContext -> REQUEST;
   TenantState -> SESSION.
1. **AsyncInjector**: use `asyncio.gather` for I/O-bound workloads
1. **Avoid overusing DI**: simple functions do not need DI

---

## FAQ

Moved to [00 Examples and FAQ Appendix](03_EXAMPLES_FAQ_APPENDIX.md).

---

## Next Steps

> **Section Goal**: Plan the learning path and ways to contribute.

### Deepen Understanding

1. **Architecture**: Read [01 Architecture Layers and DSL](../01/01_LAYERS_DSL.md) and
   [01 Module Dependencies and Extensions](../01/02_CONCURRENCY_GRAPH.md). Focus: five-layer architecture,
   three-tier concurrency model, DependencyGraph algorithms.
1. **Type system**: Read [02 Core Type System Specification](../02/01_CORE_TYPES_SPEC.md) and
   [02 Type Constraints and Generics](../02/02_ADVANCED_TYPES.md). Focus: Monad law validation, generic
   constraints, variance rules.
1. **Implementation**: Read
   [03 Core Type Implementation](../03/01_CORE_TYPES_IMPLEMENTATION.md) +
   [03 Dependency Injection System Implementation](../03/02_DI_SYSTEM.md) + [03 Utility Implementations](../03/03_UTILITIES.md).
   Focus: core algorithms, optimization techniques, edge case handling.

### Implementation Guide

See [05 Implementation Guide](../05/01_IMPLEMENTATION_GUIDE.md):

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

### Contribute

Development happens in the `di-effect` monorepo. Clone the repo and enter it, then:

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

---

## ADR Quick Index

Moved to [00 Examples and FAQ Appendix](03_EXAMPLES_FAQ_APPENDIX.md).

---

## Glossary

Moved to [00 Examples and FAQ Appendix](03_EXAMPLES_FAQ_APPENDIX.md).
