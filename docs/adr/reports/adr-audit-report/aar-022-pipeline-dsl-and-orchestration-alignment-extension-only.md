---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Pipeline DSL and Orchestration Alignment - Extension-only

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)
- The data-platform guide set ([Data Platform Guide](../../../guides/data-platform/README.md),
  [Data Platform Overview](../../../guides/data-platform/data-platform-overview.md),
  [Data Platform DSL](../../../guides/data-platform/dsl.md),
  [Data Platform Adapters](../../../guides/data-platform/adapters.md),
  [Data Platform Appendix](../../../guides/data-platform/appendix.md)) is the intended human-facing
  source for DSL and orchestration; it mirrors ADR-034/ADR-035. If a consolidated
  `DATA_PLATFORM_DSL_AND_ORCHESTRATION.md` is created, it must be derived from this set only.
- Pipeline DSL stays in extensions; core has no parser and no new runtime layers.
- PipelineSpec and StepSpec are immutable extension SSOTs (ADR-034) and compile to core Computation
  and Injector.
- Pipeline edges are distinct from DI dependencies; adapters preserve both graphs without
  conflation.
- Orchestration adapters map PipelineSpec deterministically and preserve local Injector parity.
- No implicit parallelism in the sync core path; concurrency is orchestrator-level or
  AsyncInjector-level.
- Trigger metadata (`trigger.*`) is adapter-mapped; event triggers require `trigger.source` and
  `trigger.event`; schedule vs event conflicts fail fast.
- Policy precedence is explicit: step overrides pipeline; limits resolve to lower bounds.

**Continued**:

- Policy namespaces (e.g., quality, lineage, governance, audit, ownership, partition, backfill,
  resource, sla, schema, catalog, obs, cache, trigger, source, sink, sql, ddb, lifecycle, release)
  are extension-owned and adapter-mapped.
- Metadata keys are dot-separated and lower-case; the policy registry
  ([`di_effect_data/pkgdata/policy/registry.toml`][ref-1]) is the key-level SSOT (ADR-034/ADR-035);
  [Policy DSL - Metadata Keys][ref-2] is the mirror. Validation is strict in CI; runtime warns and
  preserves unknown keys.
- Machine-readable exports (JSON) are optional and extension-owned; when present they are derived
  from the policy registry.
- Registry format choice: TOML is the policy registry SSOT (comments, stable diff, deterministic
  parsing via `tomllib`/`tomli`); Policy DSL - Metadata Keys is the documentation mirror; JSON is an
  optional export for tooling; YAML remains config-only because typing/anchors and parser variance
  make it a poor schema SSOT. This is the simplest single-SSOT design that stays diff-friendly and
  reviewable.
- Audit metadata (`audit.sink`) and ownership fields (`ownership.team`, `ownership.contact`) are
  included in the policy registry and Policy DSL - Metadata Keys mirror; adapters preserve them when
  present.
- Governance validation profile requires `audit.sink` and `ownership.team` in CI; runtime warns if
  missing and preserves unknown keys.
- `catalog.owner` is data product ownership; `ownership.team` is pipeline operational ownership;
  they may match but are not interchangeable.
- Runtime overrides are explicit and logged; adapter defaults apply only when metadata is missing.
- Runtime context is normalized (run_id, task_id, schedule_time, attempt, upstream_tasks) for
  traceability and parity tests.
- Event run keys are deterministic (event.id plus optional partition) to support dedup in adapters.
- Data passing defaults to materialized datasets; in-memory passing is local-only.

**Continued**:

- Extension packages must provide parity tests: local Injector run vs orchestrator export.
- Config remains external and typed; DSL stays code-as-config with no custom parser in core.

[ref-1]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[ref-2]: ../../../guides/data-platform/appendix.md#policy-dsl---metadata-keys
