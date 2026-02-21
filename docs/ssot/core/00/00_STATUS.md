# DI + Effect Framework - Project Status Report

- **Last Updated**: 2026-02-14
- **Status**: Complete
- **Project Status**: Implementation complete; core + extension packages shipped; SSOT checks automated; tests green (1437 passed, 1 deselected; zero skipped), 96.52% line coverage (matrix py36-py313; local py313)
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Executive Summary

The DI + Effect framework is fully implemented in the monorepo, based on 35 ADRs (34 Accepted / 0 Draft / 1 Superseded, see adr/README). Core runtime, extensions, tests, and documentation are aligned with SSOT.

**Key achievements**:

- 35 ADRs registered (34 Accepted / 0 Draft / 1 Superseded)
- 30 packages implemented across Tier 1-5 (see planning/00/01_ECOSYSTEM_PLAN.md for the full list)
- 1437 passed, 1 deselected; 96.52% line coverage (matrix py36-py313; local py313)
- Progressive compilation + shared plan cache + metrics implemented
- SSOT checks automated via policy gates; the policy registry (`di_effect_data/policy/registry.toml`) is the metadata key SSOT and Appendix A in `guides/data-platform/90_APPENDIX.md` is the documentation mirror
- 12-member expert committee approval (8.2/10); P0 issues fixed (2026-01-22)

______________________________________________________________________

## Document List

### Core design documents

| Document                                                                                                                                                                         | Lines | Content                                            |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | -------------------------------------------------- |
| [../00/01_QUICK_START.md](../00/01_QUICK_START.md)                                                                                                                               | 776   | Quick start, core concepts, API reference          |
| [../00/02_EXAMPLES_FAQ.md](../00/02_EXAMPLES_FAQ.md)                                                                                                                             | 166   | Examples, performance, FAQ                         |
| [../01/01_LAYERS_DSL.md](../01/01_LAYERS_DSL.md) + [../01/02_CONCURRENCY_GRAPH.md](../01/02_CONCURRENCY_GRAPH.md)                                                                | 1249  | Architecture, concurrency model, data flow         |
| [../02/01_CORE_TYPES_SPEC.md](../02/01_CORE_TYPES_SPEC.md) + [../02/02_ADVANCED_TYPES.md](../02/02_ADVANCED_TYPES.md)                                                            | 1265  | Type system, five-layer architecture, generics     |
| [../03/01_CORE_TYPES_IMPLEMENTATION.md](../03/01_CORE_TYPES_IMPLEMENTATION.md) + [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md) + [../03/03_UTILITIES.md](../03/03_UTILITIES.md) | 1955  | **Full implementation code (core modules)**        |
| [../03/04_HOOKS_PLUGINS.md](../03/04_HOOKS_PLUGINS.md) + [../03/05_TESTING.md](../03/05_TESTING.md)                                                                              | 999   | Plugin system, testing standards                   |
| [../04/01_COMPILATION_CACHE.md](../04/01_COMPILATION_CACHE.md) + [../04/02_LIFECYCLE_DIAGNOSTICS.md](../04/02_LIFECYCLE_DIAGNOSTICS.md)                                          | 1126  | Advanced feature implementation                    |
| [../05/01_IMPLEMENTATION_GUIDE.md](../05/01_IMPLEMENTATION_GUIDE.md)                                                                                                             | 166   | 4-phase implementation roadmap + type system guide |
| [adr/README.md](../../adr/README.md)                                                                                                                                             | 147   | 35 ADR decisions                                   |
| [../../planning/README.md](../../planning/README.md)                                                                                                                             | 23    | Planning overview (landing summary)                |

**Counts**: see [../README.md](../README.md) Document Statistics

______________________________________________________________________

## ADR Decision Summary

SSOT: [adr/ADR_INDEX.md](../../adr/ADR_INDEX.md) (README is a reading guide)

**Overview**:

- **P0**: ADR-001, ADR-002, ADR-004, ADR-005, ADR-009, ADR-023, ADR-028, ADR-029, ADR-030, ADR-032, ADR-033
- **P1**: ADR-003, ADR-006, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-013, ADR-020, ADR-025, ADR-027, ADR-031, ADR-034
- **P2**: ADR-014, ADR-015, ADR-016, ADR-017, ADR-018, ADR-021, ADR-022, ADR-024, ADR-026, ADR-035

**Status notes**:

- **Accepted**: Core decisions finalized and implemented in codebase
- **Draft**: None (all extension contracts accepted)
- **Superseded**: Merged or replaced, kept as historical record

______________________________________________________________________

## Technical Architecture

### Module structure

```text
src/di_effect_core/
|-- __init__.py
|-- types.py # ADR-009: core TypeVar registry
|-- exceptions.py # ADR-007: Error base class + framework errors
|-- result/
| |-- __init__.py
| |-- core.py # ADR-023: Result/Success/Failure
| |-- safe.py # ADR-023: Safe boundary (explicit capture)
| |-- logging.py # ADR-023: to_log_dict (delegates to serde.safe_encode)
| +-- extensions.py # ADR-024: non-core combinators
|-- serde.py # ADR-026: safe_encode + SafeJSONEncoder
|-- effect.py # Layer 1: Effect[R, E, T]
|-- computation.py # Layer 2: Computation[R, E, T]
|-- graph.py # ADR-018: Mermaid + JSON
|-- registry.py # ADR-013: versioning and registry
|-- scope.py # ADR-005: Request/Session scope management
|-- normalize.py # canonicalization helpers
|-- pmap_utils.py # pyrsistent pmap helper
|-- injector.py # base injector
|-- injector/threading.py # ADR-012: lock-free reads, locked Scope writes
|-- injector/asyncio.py # ADR-010: asyncio.gather + to_thread shim
|-- compiler.py # ADR-013: ExecutionPlan compilation
|-- lazy.py # B-3: cycle breaking
|-- hooks.py # ADR-027: hook system
```

**Core code**: ~2500 lines of production-grade implementation

### Dependency graph

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph CoreFlow["Core Flow"]
 direction TB
 exceptions["exceptions.py"] --> result_core["result/core.py"] --> effect["effect.py"] --> computation["computation.py"]
 end
 injector["injector.py"]
 subgraph Support["Support"]
 direction TB
 depgraph["graph.py"]
 registry["registry.py"]
 scope["scope.py"]
 lazy["lazy.py"]
 hooks["hooks.py"]
 end
 subgraph Variants["Variants"]
 direction TB
 injector --> thread_safe["thread_safe inj.py"]
 injector --> async["async injector.py"]
 end
 computation --> injector
 depgraph --> injector
 registry --> injector
 scope --> injector
 lazy --> injector
 hooks --> injector
 classDef module fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 class exceptions,result_core,effect,computation,injector,thread_safe,async,depgraph,registry,scope,lazy,hooks module
```

### Key technology stack

| Layer         | Technology                                 | Purpose                             |
| ------------- | ------------------------------------------ | ----------------------------------- |
| Core          | di_effect_compat.attrs (attrs wrapper)     | Immutable data classes              |
| Core          | pyrsistent                                 | Persistent data structures          |
| Core          | graphlib (networkx optional)               | Dependency graph algorithms         |
| Compatibility | contextvars                                | Request/Session scope isolation     |
| Performance   | makefun                                    | Signature preservation              |
| Performance   | cachetools                                 | TTL cache                           |
| Concurrency   | threading                                  | Scope write locks                   |
| Concurrency   | asyncio                                    | Async concurrency                   |
| Tools         | lazy-object-proxy                          | Lazy[T]                             |
| Observability | hooks + optional sinks (extensions/caller) | Structured logging/metrics          |
| Extension     | opentelemetry                              | Optional telemetry (extension-only) |

______________________________________________________________________

## Implementation Status - Completed

### Timeline - Completed

```text
Phase 1: MVP (completed)
|-- exceptions.py (1 day)
|-- result/core.py (1.5 days)
|-- registry.py (1 day)
|-- injector.py (2 days)
|-- graph.py (2.5 days)
+-- Tests (2 days)

Phase 2: Core features (completed)
|-- effect.py (2 days)
|-- computation.py (3 days)
|-- injector/threading.py (2 days)
|-- injector/asyncio.py (3 days)
|-- scope.py (2 days)
+-- Tests + docs (3 days)

Phase 3: Advanced features (completed)
|-- Progressive compilation (2 days)
|-- GlobalCache (1 day)
|-- Constructor injection (1 day)
|-- Lazy[T] (2 days)
|-- Lifecycle (1 day)
+-- Diagnostics (1 day)

Phase 4: Production readiness (completed)
|-- OpenTelemetry plugin (2 days, extension-only)
|-- Full documentation (2 days)
+-- Performance tuning (1 day)

Total: 38 days (code implementation, completed)
```

### Effort estimation

| Category                      | Effort         | Notes                                                                |
| ----------------------------- | -------------- | -------------------------------------------------------------------- |
| Core architecture (ADR 1-13)  | 20-22 days     | Five-layer architecture, concurrency model, compilation optimization |
| Auto-accepted (B-1 to B-6)    | 9.5 days       | Cache, safety, cycle detection, generics, cleanup, diagnostics       |
| Optional features (P2)        | 3.5 days       | Mermaid + JSON, visualization, OTel plugin (extension-only)          |
| **Code subtotal**             | **38 days**    |                                                                      |
| Documentation rewrite (00-05) | 25-30 days     | 00-05 complete, ongoing maintenance                                  |
| New docs (06)                 | 2-3 days       | Implementation guide                                                 |
| **Documentation subtotal**    | **27-33 days** |                                                                      |
| **Total effort**              | **65-71 days** |                                                                      |

______________________________________________________________________

## Quality Assurance

### Testing strategy

```text
tests/
|-- unit/
| |-- di_effect_core/ # core injector/graph/policy/async unit tests
|-- integration/
| |-- di_effect_core/ # DI flow + async flow integration
| |-- di_effect_db/ # connector smoke (DB)
| |-- di_effect_stream/ # connector smoke (stream)
| |-- examples/ # examples smoke
|-- property/
| |-- di_effect_core/ # opt-in property tests
| |-- di_effect_data/ # opt-in property tests
+-- e2e/
  +-- data_platform/ # opt-in quant daily e2e
```

- **Coverage targets**: Line >= 95%, Branch >= 90%
- **Current results**: 1437 passed, 1 deselected; 96.52% line coverage (matrix py36-py313; local py313)

### Code quality

```bash
# Type checking
RUN-90

# Code style / static analysis
RUN-91 # Ruff check (Python 3.7+)
RUN-92 # Ruff format check (Python 3.7+)

# Test coverage
RUN-94
```

______________________________________________________________________

## Risks and Challenges

### Technical risks

| Risk                                   | Probability | Impact | Mitigation                            |
| -------------------------------------- | ----------- | ------ | ------------------------------------- |
| Concurrency bugs are hard to reproduce | Medium      | High   | Extensive automated concurrency tests |
| Performance targets not met            | Low         | Medium | Progressive optimization, profiling   |
| Graph algorithm bottlenecks            | Low         | Low    | O(V+E) validated as acceptable        |
| ADR decision changes                   | Low         | High   | Versioning, fast rollback             |

### Delivery risks

| Risk                    | Probability | Impact | Mitigation                        |
| ----------------------- | ----------- | ------ | --------------------------------- |
| Schedule estimate drift | Medium      | Medium | 20% buffer                        |
| Insufficient resources  | Low         | High   | Phased delivery, clear priorities |
| Testing gaps            | Medium      | High   | TDD, tests first                  |

______________________________________________________________________

## P0 Fixes Summary

### Fixes completed - 2026-01-22

**Issue #1: Computation.from_function closure binding bug**

- Updated ../02/01_CORE_TYPES_SPEC.md (type definitions)
- Updated ../03/01_CORE_TYPES_IMPLEMENTATION.md (implementation code)
- Simplified to `return cls(_fn=fn)` direct wrapping

**Issue #2: Result type definition error**

- Updated ../02/01_CORE_TYPES_SPEC.md + ../03/01_CORE_TYPES_IMPLEMENTATION.md
- Success/Failure are closed hierarchy `Generic[E, T]`
- Union is only for local narrowing, not semantic SSOT
- Added `Result.success` / `Result.failure` constructors and Safe boundary notes

**Issue #3: Registry version race**

- Updated ../03/02_DI_SYSTEM.md (Registry implementation)
- Added `threading.RLock()` to protect all version operations
- `register()` wrapped in `with self._lock`
- Version increment moved to the end of register to ensure atomicity
- Added locks to `unregister()`, `get_global_version()`, `snapshot_versions()`

**Review status update**:

- All critical issues resolved
- Estimated score: 7.06/10 -> 8.2/10

______________________________________________________________________

## Next Actions

### Immediate actions - release readiness

1. **ADR gate follow-ups**

- ADR-034: determinism tests + policy registry lint
- ADR-035: parity tests + deterministic export ordering + policy registry lint

2. **Release prep**

- [OK] Update version + changelog (2026-01-31, v0.3.0)
- [ ] Publish packages

### Short-term goals - 2 weeks

- External review of data/orchestration extensions
- Capture performance baselines and track regressions

### Mid-term goals - 6 weeks

- Publish v1.0 with release notes

### Long-term goals - 10 weeks

- Enterprise rollout playbook + adoption guides
- Observability integrations validated in production-like environments

______________________________________________________________________

## Appendix

### Key decision recap

**Why five layers?**

- Result\[E, T\]: explicit error boundary
- Effect\[R, E, T\]: pure composition, composable
- Computation\[R, E, T\]: extension carrier and dependency metadata
- Registry/Scope: dependency management
- Injector: runtime orchestration
  -> Clear separation of concerns

**Why keep both networkx and graphlib?**

- graphlib provides stdlib topological sorting and deterministic cycle detection (default path; older versions use graphlib_backport with same import path)
- networkx provides full cycle enumeration and advanced graph analysis (optional)
- Together they cover core dependency graph analysis needs without a hard dependency

**Why use flat_map naming?**

- Familiarity in the Python ecosystem (Scala style)
- Self-explanatory (flatten + map)
- Avoids ambiguity with common Python names (functools.partial, socket APIs)

**Why not parallel dependency resolution?** (ADR-014)

- High complexity cost
- AsyncInjector already provides a better option
- Typical scenario gain < 10%

### References

- [Python Functional Programming HOWTO](https://docs.python.org/3/howto/functional.html)

- [Dependency Injection Principles](https://martinfowler.com/articles/injection.html)

- [Effect Systems](https://www.microsoft.com/en-us/research/publication/effect-handlers-evidently/)

- [networkx Documentation](https://networkx.org/documentation/stable/)

- [graphlib Documentation](https://docs.python.org/3/library/graphlib.html)

- **Project Contact**: [Your Team]

- **Last Review**: 2026-02-08 (Matrix smoke logs refreshed; fast run)

- **Next Review**: Release readiness review

______________________________________________________________________

## Change Log (Minor)

Note: Some entries mention skipped tests from the legacy env-gated regime; zero-skip policy is now enforced (stubs default).

| Version | Date       | Summary                                                                                                                                                                                                                                                                  |
| ------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 7.64    | 2026-02-08 | Add data-platform evidence snapshots, dataset identity validation, and artifact hygiene smoke.                                                                                                                                                                           |
| 7.63    | 2026-02-08 | Refresh progress next actions (data-platform gate + artifact hygiene)                                                                                                                                                                                                    |
| 7.62    | 2026-02-08 | Fix SSOT path references in spec/plan/runner and ecosystem plan                                                                                                                                                                                                          |
| 7.61    | 2026-02-08 | Align planning checklists, registry statuses, and SSOT references                                                                                                                                                                                                        |
| 7.60    | 2026-02-08 | Add cross-scenario asset identity contract + runbook gate guidance                                                                                                                                                                                                       |
| 7.59    | 2026-02-08 | Enforce Status + Last Updated/Date in SSOT metadata (SSOT-26) + style guide v1.24                                                                                                                                                                                        |
| 7.58    | 2026-02-08 | Expand data-platform overview + add package build target sync/check (RUN-08/RUN-67)                                                                                                                                                                                      |
| 7.57    | 2026-02-08 | Add SSOT metadata lint (Reference map required) + style guide v1.23                                                                                                                                                                                                      |
| 7.56    | 2026-02-08 | Add markdown structure lint (table consistency + heading hierarchy) + style guide v1.22                                                                                                                                                                                  |
| 7.55    | 2026-02-08 | Matrix smoke run py36-py313 green (1437 passed, 1 deselected) + thematic break lint expanded                                                                                                                                                                             |
| 7.54    | 2026-02-05 | Add RunContext contract + run.context.required policy key; propagate to pipeline/export and update data-platform docs                                                                                                                                                    |
| 7.53    | 2026-02-05 | Add universe construction + constraint automation and reference services validation rules                                                                                                                                                                                |
| 7.52    | 2026-02-05 | Extend domain modeling with unified instrument schema, FX/crypto, and primary/secondary frequency coverage                                                                                                                                                               |
| 7.51    | 2026-02-05 | Add reference services SSOT (calendar/symbology/universe/derivatives chains)                                                                                                                                                                                             |
| 7.50    | 2026-02-05 | Add CSVOptions SSOT doc and RunContext references in DSL/Spec/Runner                                                                                                                                                                                                     |
| 7.49    | 2026-02-05 | Extend domain modeling with derivatives, ETF, and intraday session semantics                                                                                                                                                                                             |
| 7.48    | 2026-02-05 | Add data-platform domain modeling SSOT (RunContext, PIT semantics, calendar/symbology/universe, CSV options baseline)                                                                                                                                                    |
| 7.47    | 2026-02-05 | Centralize CSV char normalization in core; reuse optional string normalization in stdlib headers; standardize Allure suite hierarchy (layer/component/module)                                                                                                            |
| 7.46    | 2026-02-05 | Normalize delimiter validation across core/stdlib, remove unused attrs slot flag, refresh matrix logs (1354 passed)                                                                                                                                                      |
| 7.45    | 2026-02-05 | Add Stage 5 feature store PoC + ML guide evidence; fix pytest fixtures rewrite warning and timezone-aware timestamps                                                                                                                                                     |
| 7.44    | 2026-02-05 | Extend Stage 4 compliance PoC with audit events (access/redaction/budget); update governance evidence                                                                                                                                                                    |
| 7.43    | 2026-02-05 | Refresh matrix logs (py36-py313) + Allure single-file report; maintain zero-skip policy                                                                                                                                                                                  |
| 7.42    | 2026-02-05 | Add streaming backpressure ratio signal + Stage 3 PoC evidence; extend monitoring helper and tests                                                                                                                                                                       |
| 7.41    | 2026-02-04 | Add data API contract helper + extend Stage 2 governance PoC with BI/data API contracts, DataHub payloads, data map view                                                                                                                                                 |
| 7.40    | 2026-02-04 | Add BI contract helper + register `bi.*` metadata keys; extend Stage 2 governance PoC/test; sync policy appendix                                                                                                                                                         |
| 7.39    | 2026-02-04 | Add binlog IO connector + binlog CDC helper; enforce source.pk for binlog; update binlog docs                                                                                                                                                                            |
| 7.38    | 2026-02-04 | Normalize observability metric labels (dependency/computation) + performance compile/cache metadata                                                                                                                                                                      |
| 7.37    | 2026-02-04 | Matrix run py36-py313 green (zero skips) + Allure single-file report generated via py313                                                                                                                                                                                 |
| 7.36    | 2026-02-04 | Enforce zero-skip policy in status/docs; integration tests default to stubs (`DI_EFFECT_IT_REAL=1` enables real connectors)                                                                                                                                              |
| 7.35    | 2026-02-03 | Add data-platform IO connectors (S3/OSS/FTP/Redis/RDBMS) via dataeng + object store ingestion PoC                                                                                                                                                                        |
| 7.34    | 2026-02-03 | Default orchestration exports to strict validation; add pipeline spec lint for redundant edges                                                                                                                                                                           |
| 7.33    | 2026-02-03 | Remove `etl`/`io_pipeline`/`etl_fanout` shortcuts; canonicalize `run_pipeline_with_io` + inferred edges; update tests                                                                                                                                                    |
| 7.32    | 2026-02-02 | Refresh matrix logs (py36-py313) after optional deps update; coverage range 99.97-100.00%                                                                                                                                                                                |
| 7.31    | 2026-02-02 | Refresh matrix logs (py36-py313) after updating py36 env resolution; tests passed                                                                                                                                                                                        |
| 7.30    | 2026-02-02 | Add stream vs table checkpoint consistency rules + PoC validation; tests (1081 passed, 8 skipped)                                                                                                                                                                        |
| 7.29    | 2026-02-02 | Add binlog CDC routing step (table -> merge fan-out) to clarify sink mapping; tests (1081 passed, 8 skipped)                                                                                                                                                             |
| 7.28    | 2026-02-02 | Add binlog stream checkpoint (resume cursor) to multi-table CDC PoC; tests (1081 passed, 8 skipped)                                                                                                                                                                      |
| 7.27    | 2026-02-02 | Extend binlog CDC PoC to multi-table (orders/customers) with per-table zippers + checkpoints; tests (1081 passed, 8 skipped)                                                                                                                                             |
| 7.26    | 2026-02-02 | Normalize binlog file/pos into `source_seq`; checkpoint emits binlog metadata; tests (1081 passed, 8 skipped)                                                                                                                                                            |
| 7.25    | 2026-02-02 | Attach binlog CDC metrics + checkpoint into payload/Allure evidence; tests (1081 passed, 8 skipped)                                                                                                                                                                      |
| 7.24    | 2026-02-02 | Extend binlog CDC PoC with metrics output (ops/lag/table counts); tests (1081 passed, 8 skipped)                                                                                                                                                                         |
| 7.23    | 2026-02-02 | Consolidate example IO helpers (require/resolve_db_path/write_csv/json/jsonl) to enforce SSOT/DRY; tests (1081 passed, 8 skipped)                                                                                                                                        |
| 7.22    | 2026-02-02 | Add binlog CDC -> PIT PoC + docs + smoke test; tests (1081 passed, 8 skipped)                                                                                                                                                                                            |
| 7.21    | 2026-02-02 | Refactor CDC/PIT PoC to reuse shared CDC utilities; tests (1080 passed, 8 skipped)                                                                                                                                                                                       |
| 7.20    | 2026-02-01 | Add multi-source PIT PoC + docs + smoke test; tests (1080 passed, 8 skipped)                                                                                                                                                                                             |
| 7.19    | 2026-02-01 | Add multi-source fusion PoC + Allure metadata (env/categories/history) + faker optional tests; tests (1079 passed, 8 skipped)                                                                                                                                            |
| 7.18    | 2026-02-01 | Add RDBMS CDC -> PIT zipper PoC + docs; tests (1070 passed, 9 skipped)                                                                                                                                                                                                   |
| 7.17    | 2026-02-01 | Add RDBMS -> DolphinDB PoC (MySQL-style) + smoke tests; tests (1069 passed, 9 skipped)                                                                                                                                                                                   |
| 7.16    | 2026-02-01 | Remove MongoDB connector (use DolphinDB TextDB); add Aliyun OSS optional helpers; refresh optional requirements; tests (1078 passed, 8 skipped)                                                                                                                          |
| 7.15    | 2026-02-01 | Refine DB/object store PoC to use `etl` + `run_pipeline_with_io` snippet; harden polars optional tests; tests (1067 passed, 9 skipped)                                                                                                                                   |
| 7.14    | 2026-02-01 | Add fan-out via shared outputs + `run_pipeline_with_io` support; refresh multi-sink PoC; tests (1066 passed, 10 skipped)                                                                                                                                                 |
| 7.13    | 2026-02-01 | Add `run_pipeline_with_io` shortcut + IO runner wrapper; tests (1062 passed, 10 skipped)                                                                                                                                                                                 |
| 7.12    | 2026-02-01 | Extend `etl` shorthand with builder options; tests (1060 passed, 10 skipped)                                                                                                                                                                                             |
| 7.11    | 2026-02-01 | Add `etl` shorthand + DSL doc alignment; restore module docstrings; tests (1059 passed, 10 skipped)                                                                                                                                                                      |
| 7.10    | 2026-02-01 | Add DB/object store PoC + IO runtime runner + tests (1058 passed, 10 skipped)                                                                                                                                                                                            |
| 7.9     | 2026-02-01 | Add multi-sink fan-out PoC + example + tests (1047 passed, 10 skipped)                                                                                                                                                                                                   |
| 7.8     | 2026-02-01 | Close remaining branch gaps; 100% coverage achieved (1046 passed, 10 skipped)                                                                                                                                                                                            |
| 7.7     | 2026-02-01 | Fix Allure results pre-create + expand db connector coverage (1009 passed, 10 skipped), 99.15% line coverage                                                                                                                                                             |
| 7.6     | 2026-02-01 | Expand dataframe/db/sql tests + structlog coverage run (994 passed, 10 skipped), 98.74% line coverage                                                                                                                                                                    |
| 7.5     | 2026-02-01 | Expand SQL helper tests (params/mode overrides), refresh coverage to 96.65% line (949 passed, 13 skipped)                                                                                                                                                                |
| 7.4     | 2026-02-01 | Add SQL runtime helpers (params/mode/runner) + tests (945 passed, 13 skipped), update coverage to 96.55% line                                                                                                                                                            |
| 7.3     | 2026-02-01 | Add SQLAlchemy SqlExecutor + SQL helpers + tests (938 passed, 13 skipped), update coverage to 96.67% line                                                                                                                                                                |
| 7.2     | 2026-02-01 | Add `require_optional` helper + WSGI demo service + WSGI smoke test + tier/internal/BOM gates + policy runner; refresh tests (875 passed), maintain 100% coverage                                                                                                        |
| 7.1     | 2026-02-01 | Add governance (DataHub/OpenLineage) + event (Kafka/Postgres) adapters; refresh tests (870 passed), maintain 100% coverage                                                                                                                                               |
| 7.0     | 2026-02-01 | Add data quality check catalog (row_count/schema/drift); refresh tests (836 passed), maintain 100% coverage                                                                                                                                                              |
| 6.9     | 2026-01-31 | Consolidate compat shims into patches; add ContextBuilder for scope bindings; reuse core normalize in stdlib casting/typeguards; add compat import lint                                                                                                                  |
| 6.8     | 2026-01-31 | Remove legacy alias + re-exports; OpenAI adapter new interface only; version bump to 0.3.0; Allure + performance checks refreshed                                                                                                                                        |
| 6.7     | 2026-01-31 | Fast-path hook suppression when no listeners; plan resolver pre-splitting; tests 822 passed; compilation speedup back above target                                                                                                                                       |
| 6.6     | 2026-01-31 | Add lazy override plan coverage; reduce redundant override dict copies; matrix green (763 passed)                                                                                                                                                                        |
| 6.5     | 2026-01-31 | Refresh matrix logs (py36-py313) after compatibility updates                                                                                                                                                                                                             |
| 6.4     | 2026-01-28 | Status update: update package count, test counts, matrix coverage, and SSOT alignment markers                                                                                                                                                                            |
| 6.3     | 2026-01-27 | Implementation complete: progressive compilation, shared plan cache, plan cache metrics; extensions (data, orchestration, perf, observability) implemented; tests green, 100% coverage, Allure report generated                                                          |
| 6.2     | 2026-01-22 | P0 fixes: core docs (`../02/01_CORE_TYPES_SPEC.md`, `../03/01_CORE_TYPES_IMPLEMENTATION.md`, `../03/02_DI_SYSTEM.md`, `../00/00_STATUS.md`) updated; simplify Computation.from_function; rewrite Result types; add Registry thread-safety; status set to design complete |
