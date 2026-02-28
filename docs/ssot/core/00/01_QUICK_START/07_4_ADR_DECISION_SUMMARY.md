# 00.4 ADR Decision Summary

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_QUICK_START.md](../01_QUICK_START.md)

> **Section Goal**: Quick overview of key architecture decisions.

**About output in examples**: These examples capture output as return values to keep data-only
flows. In production, use structured logging (such as structlog) or return data objects. See
**ADR-011: Observability Strategy**.

---

## 4.1 Core ADRs - first 11

| ADR     | Decision                       | Key Impact                                                      |
| ------- | ------------------------------ | --------------------------------------------------------------- |
| **001** | Pyrsistent immutability        | DependencyGraph uses pmap/pset                                  |
| **002** | Five-layer Effect architecture | Result/Effect/Computation/Registry/Scope/Injector split         |
| **003** | Effect standardization         | Keep it simple, no Effect expansion in 1.0                      |
| **004** | Injector.run returns Result    | Business errors are explicit; framework errors raise exceptions |
| **005** | Scope abstraction              | SINGLETON/TRANSIENT/REQUEST/SESSION lifecycles                  |
| **006** | Constructor injection          | @di.injectable/@di.register decorators                          |
| **007** | Exception taxonomy             | Framework errors inherit Error base                             |
| **008** | Backports integration          | Python 3.6-3.13 compatibility                                   |
| **009** | Type variable management       | Central TypeVar registry (R, E, T; A/B only theoretical)        |
| **010** | Async processing               | AsyncInjector with `asyncio.gather`                             |
| **011** | Observability strategy         | Return, Do Not Print (return data objects)                      |

---

## 4.2 Auto-Accepted Items - 6 non-controversial

| Item    | Content                              | Effort  |
| ------- | ------------------------------------ | ------- |
| **B-1** | signature cache (compat.cache.cache) | 0.5 day |
| **B-2** | reflection safety limits             | 0.5 day |
| **B-3** | Lazy[T] breaks cycles                | 3 days  |
| **B-4** | generic constraint (E: bound)        | 0.5 day |
| **B-5** | Lifecycle protocol                   | 2 days  |
| **B-6** | detailed diagnostics                 | 3 days  |

---

## 4.3 Other Key Decisions - ADR-007 to ADR-033

| ADR     | Decision                     | Notes                                                                    |
| ------- | ---------------------------- | ------------------------------------------------------------------------ |
| **007** | Exception taxonomy           | Framework errors inherit Error base                                      |
| **008** | Backports integration        | Python 3.6-3.13 compatibility                                            |
| **009** | Type variable management     | Central TypeVar registry (R, E, T; A/B only theoretical)                 |
| **010** | Async processing             | AsyncInjector with `asyncio.gather`                                      |
| **011** | Observability strategy       | Return, Do Not Print (return data objects)                               |
| **012** | Thread safety                | ThreadSafeInjector (lock-free reads, locked Scope writes)                |
| **013** | Progressive compilation      | Versioned plan, speedup targets in `guides/perf/01_BENCHMARKS.md`        |
| **014** | Parallel resolution          | Not in 1.0 (use AsyncInjector)                                           |
| **015** | OpenTelemetry                | Pluggy hooks support (extension-only)                                    |
| **016** | Global cache                 | Optional GlobalCache overlay (process-local; HybridCache extension-only) |
| **017** | HKT simulation               | Not in 1.0 (ecosystem not mature)                                        |
| **018** | Graph export + visualization | Mermaid + JSON formats + stats output                                    |
| **020** | Enterprise architecture      | Multi-repo strategy plan                                                 |
| **021** | Config adapter               | Typed config via dynaconf/python-dotenv; no custom parser                |
| **022** | Operator laws                | Result/Effect operator laws + law checks                                 |
| **023** | Result definition            | Success/Failure algebra; explicit error channel                          |
| **024** | Result extensions            | Non-core combinators live in extensions                                  |
| **025** | Optional dependencies        | Lazy imports; adapter rules; no core bloat                               |
| **026** | Serialization                | Safe JSON encoding with size/recursion bounds                            |
| **027** | Hook taxonomy                | Hook names + payload contracts (core emits)                              |
| **028** | Error channel strategy       | Business errors in Result; framework errors as exceptions                |
| **029** | MapBackend strategy          | Compat-owned backends; core uses stable map API                          |
| **030** | DepKey policy                | TypeKey/NameKey + alias rules (deterministic identity)                   |
| **031** | Field capability absorption  | No facade; absorb capabilities into core contracts                       |
| **032** | Compat boundary              | `di-effect-compat` is public; no core re-exports                         |
| **033** | Cycle policy                 | Deterministic cycle handling + Lazy[T] rules                             |

---

## 4.4 Extension Boundary ADRs - Accepted

| ADR     | Decision                       | Notes                                                              |
| ------- | ------------------------------ | ------------------------------------------------------------------ |
| **034** | Pipeline DSL specification     | Extension-only PipelineSpec/StepSpec + metadata schema             |
| **035** | Orchestration adapter contract | Deterministic export ordering + parity tests; adapter policy rules |
