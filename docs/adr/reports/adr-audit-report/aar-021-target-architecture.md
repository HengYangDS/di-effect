---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Target Architecture

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

---

## Identity and Keying

- **DepKey** = `TypeKey | NameKey` (explicit wrappers).
- **TypeKey**: wraps type for static typing and type-based DI.
- **NameKey**: wraps canonical string for name-based DI and graph export.
- **Path** resolves to NameKey with canonical dot-joined segments.
- **Alias rules**: cross-conversion only via explicit alias mapping.

### Scope and Cache

- Scopes: `SINGLETON`, `TRANSIENT`, `REQUEST`, `SESSION`.
- Session scope is the canonical tenant-level scope.
- ScopeManager uses contextvars and exposes clear_session.
- Lifecycle protocol is explicit: optional `__post_init__` and `__pre_destroy__` or context manager
  hooks are invoked deterministically.
- ScopedCache is default; GlobalCache is optional and separate.
- HybridCache is optional, gated by profiling, in `di-effect-core.runtime` with optional
  provider-backed activation in `di-effect-adapters.redis`.

### Field Capability Absorption - No Facade

- NameKey and Path provide string-based identity; no implicit conversion between type and name keys
  (type shorthand normalizes to TypeKey only).
- Registry supports named registrations and metadata; graph export fidelity is defined separately
  (see Graph Export).
- DependencyGraph exposes explicit edge operations; entangling is a graph concern, not a facade.
- Injector provides resolve and run; any convenience helpers remain thin functions.
- Any DSL is syntax-only and compiles to core constructs; no new runtime monad types in core.
- Metaphor-first wrappers are removed from core; no facade remains.
- Breaking change: prior Field names are removed from core; no compatibility layer in core.

**Continued**:

- Affected ADRs: ADR-030 (DepKey/Path), ADR-005 (scopes), ADR-018 (graph export), ADR-016 (cache
  policy), ADR-031 (facade removal).

### Functional Abstraction Boundary

- Core exposes Result and Effect as the only FP abstractions.
- Computation is a policy wrapper over Effect, not an FP abstraction.
- IO/State/Reader/Writer live in `di-effect-core.computation` and compile to Effect.
- No HKT or typeclass machinery in core; use explicit adapters.

### Concurrency and Thread Safety

- Sync Injector is single-threaded with no implicit parallelism.
- ThreadSafeInjector is opt-in and bounded by explicit overhead targets.
- AsyncInjector governs concurrency; sync core path remains deterministic.

### Compatibility Boundary

- `di-effect-compat` owns backports and backends.
- Core depends on compat directly; `di-effect-compat` is the public import path.
- Public imports for backports live in
  `di_effect_compat.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo}` (importlib.metadata
  via `di_effect_compat.packaging.distribution`); backend selectors live in
  `di_effect_compat.runtime.map_backend`; core does not re-export them.
- Re-exports are not allowed outside the Python-portability boundary; migrations update import paths
  directly, with explicit deprecation notices in SSOT when required.
- di-effect-stdlib depends on compat and may depend on core types; core does not depend on stdlib.
- Avoid duplicate public surfaces: core must not re-export extension adapters, optional dependency
  shims, or pipeline DSL objects.

### Observability Boundary

- Core defines hook names and payload schema (ADR-027).
- Core emits hooks only; exporters are extension-only.
- Core diagnostics are data-only; no printing or logging side effects in core.
- Named registrations and graph operations use the same hook taxonomy (per ADR-027).
- OpenTelemetry API/SDK and plugins live in extensions; core has no tracing dependencies.

### Graph Export

- Graph export encodes DepKey type and canonical string.
- Mermaid and JSON exports include key metadata for round-trips.
- Graph export is diagnostic and deterministic; serialization is a separate concern.

### Testability and App Simplicity

- Default app workflow: register -> resolve or run -> Result or exception boundary.
- Deterministic behavior: no hidden global state; explicit boundaries only.
- Test doubles: registries, scopes, injectors allow straightforward substitution.
- Diagnostics are data-only; payload details follow ADR-007/028.
- App surface is minimal: Registry, Graph, Injector, and Result are sufficient; no facade is
  required.
- App-layer minimization patterns live in [Enterprise Positioning][ref-1] and
  [Code Examples](../../../guides/usage/code-examples.md); keep them extension-free by default.

### Readability, Maintainability, Extensibility

- Readability: core API stays small and consistent; each ADR owns one concept.
- Maintainability: SRP boundaries keep change localized.
- Flexibility: runtime policies are configurable without altering semantics.
- Extensibility: new features land in extensions with stable hooks and payloads.

### Integration and Performance

- Integration: core exposes stable adapter points; adapters live in extensions.
- Performance budgets are enforced via performance targets referenced by ADR-013/022/023; hot paths
  avoid abstraction overhead.
- Rigor: Result and Effect laws are validated and reviewed.

### Integration Topology - Extension Tiers

- This list is non-exhaustive; new extensions must follow adapter contracts and optional dependency
  rules.
- Dataframes: Pandas, Polars, PyArrow.
- Distributed compute: Dask, Ray.
- Orchestration: Dagster, Airflow, Prefect, DolphinScheduler.
- Pipeline DSL and orchestration adapters: di-effect-data, di-effect-orchestration.
- Storage and databases: MySQL, PostgreSQL, MSSQL, DolphinDB, DuckDB.
- Caching and messaging: Redis, Kafka, RabbitMQ.

**Continued**:

- ML and AI stacks: PyTorch.
- Data quality and schema: Great Expectations, Soda, Pandera, PyArrow.
- Lineage and catalog: OpenLineage, DataHub, OpenMetadata.
- Governance and policy: PII redaction, RBAC, audit controls.
- See [Ecosystem Plan (Monorepo + Extensions)][ref-2] for the full package panorama.

[ref-1]: ../../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
[ref-2]: ../../../planning/archive/eco-001-ecosystem-plan.md
