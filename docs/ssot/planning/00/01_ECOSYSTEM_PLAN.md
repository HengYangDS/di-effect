# 00.01 - Ecosystem Plan (Monorepo + Extensions)

- **Document Series**: 00 Planning (Part 1/4)
- **Previous**: -
- **Next**: [02_SSOT_ALIGNMENT_CHECKLIST.md](02_SSOT_ALIGNMENT_CHECKLIST.md)
- **Reading Time**: 35 minutes
- **Last Updated**: 2026-02-28
- **Status**: Active
- **Status Notes**: Approved (Architecture Committee)
- **Version**: 0.11
- **Decision Date**: 2026-01-25
- **Scope**: Monorepo structure, core scope, stdlib scope, extension panorama
- **Owner**: Architecture Committee
- **Reference map**:
  [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

## 1. Executive Summary

This plan defines the full di-effect ecosystem with a strict core and a wide extension landscape.
The five-layer core architecture remains the only runtime engine. Field capabilities are absorbed
into core contracts with no facade layer and no separate package. Extensions are tiered to keep
dependencies clear and optional.

Key outcomes:

- Core remains the runtime and semantic foundation (five layers + DSL).
  - Field capabilities are absorbed into core contracts (no facade, no separate package).
- Stdlib is split from core to avoid dependency inflation and cycles.
- A 27-package extension panorama is defined with tiered dependency rules.

### Decision Summary

- DepKey is explicit TypeKey or NameKey to prevent collisions and ambiguity.
- SESSION scope is part of core.
- ScopedCache is default; HybridCache is optional via di-effect-perf.
- backports/map_backend move to di-effect-compat; core and stdlib depend on it.
- Core exposes hooks; OpenTelemetry plugin lives in di-effect-observability; extensions provide
  sinks.
- Field capabilities are absorbed into core contracts; no facade layer in core.
- Result and Effect are the only FP abstractions in core today; IO/State/Reader/Writer live in
  di-effect-fp with a promotion path after evidence and review.
- DolphinDB is a first-class data-platform connector via `dolphindb_step` (di-effect-data) and
  adapter support (di-effect-db).

---

## 2. Goals

- Preserve the five-layer architecture as the only runtime engine.
- Absorb Field capabilities into core contracts with no facade or new runtime layers.
- Enable wide functionality via extensions without bloating core.
- Provide a migration path from prior systems.
- Define package boundaries that keep dependencies predictable.

---

## 3. Non-goals

- Rewriting the final design documents.
- Forcing a single dependency profile for all users.
- Embedding heavy integration dependencies into core.

---

## 4. Alignment with Final Design SSOT

Core stays aligned with the SSOT design set:

- [core/00/00_STATUS.md](../../core/00/00_STATUS.md)
- [core/01/01_LAYERS_DSL.md](../../core/01/01_LAYERS_DSL.md)
- [core/02/01_CORE_TYPES_SPEC.md](../../core/02/01_CORE_TYPES_SPEC.md)
- [core/03/01_CORE_TYPES_IMPLEMENTATION.md](../../core/03/01_CORE_TYPES_IMPLEMENTATION.md)
- [core/03/02_DI_SYSTEM.md](../../core/03/02_DI_SYSTEM.md)
- [core/03/03_UTILITIES.md](../../core/03/03_UTILITIES.md)
- [core/03/04_HOOKS_PLUGINS.md](../../core/03/04_HOOKS_PLUGINS.md)
- [adr/ADR_INDEX.md](../../adr/ADR_INDEX.md) and [adr/README.md](../../adr/README.md)

Field capability absorption is a core breaking change and is accepted in ADR-031; alignment across
docs is required.

---

## 5. Core Architecture Overview

Runtime layers:

- DSL layer (di.\*)
- Layer 0: Result[E, T]
- Layer 1: Effect[R, E, T]
- Layer 2: Computation[R, E, T]
- Layer 3: Dependency management (Registry + Scope)
- Layer 4: Injector (sync, thread-safe, async)

Core invariants:

- Immutability for core data structures (ADR-001).
- Return data objects, do not print (ADR-011).
- No circular dependencies inside core.
- TypeVar registry is centralized (ADR-009).
- Optional integrations are implemented as plugins, not hard deps (ADR-015).

---

## 6. Core Scope (di-effect-core)

Baseline module set (current layout):

- `__init__.py`, `constants.py`, `types.py`, `py.typed`
- `runtime/` (di.py, effect.py, lazy.py, wrapping.py)
- `result/` (base.py, outcomes.py, combinators.py, helpers.py, inspectors.py, logging.py, safe.py)
- `computation/` (core.py)
- `graph/` (core.py, models.py)
- `registry/` (registry.py, registration.py, builder.py, scope.py)
- `scope/` (manager.py, context.py, state.py, sync_ops.py, async_ops.py)
- `injector/` (core.py, threading.py, asyncio.py, resolution.py, plan_ops/, resolve_ops/,
  plan_cache/)
- `compiler/` (core.py, spec_plan.py)
- `hooks/` (core.py, plugins.py)
- `exceptions/` (base.py, contract.py, config.py, cycle.py, injection.py, missing.py, optional.py)
- Supporting modules: `collections/`, `concurrency/`, `config/`, `diagnostics/`, `events/`, `keys/`,
  `markers/`, `normalize/`, `optional/`, `policy/`, `serde/`, `typing/`
- Observability formatters and OpenTelemetry plugin live in di-effect-observability (extension-only)

### 6.1 Field Capability Absorption (inside core, no facade)

Goal: fully subsume Field capabilities in core without a separate package.

Required additions to core:

- DepKey and Path

  - DepKey is a union of TypeKey and NameKey (explicit wrappers).
  - Path monoid resolves to NameKey with canonical "a.b.c".
  - Registry and Graph accept DepKey with no implicit cross-conversion.

- Extended scope model

  - Add SESSION scope.
  - ScopeManager tracks request and session contexts via contextvars.
  - ScopeManager exposes clear_session(...) to avoid leaks.

- Scoped cache

  - Default ScopedCache supports SINGLETON, REQUEST, SESSION.

  - HybridCache is optional via di-effect-perf (enable after profiling).

  - Capability absorption (no facade)

    - Named keying uses NameKey and Path; no implicit conversion from TypeKey.
    - DependencyGraph exposes explicit edge operations; no entangle wrapper in core.
    - Injector provides resolve/run; convenience helpers are thin functions only.

  - Safe and DSL

    - Safe APIs use core Result; no Field-named wrappers exist in core.
    - DSL is syntax-only and compiles to core constructs; no new runtime monad types.

Core remains the only runtime engine; no Field facade exists and no separate runtime or dependency
system is introduced.

### 6.2 Prior Field-to-Core Mapping (migration only)

| Prior Name  | Core Equivalent                       | Notes                                   |
| ----------- | ------------------------------------- | --------------------------------------- |
| Field       | Registry + DependencyGraph + Injector | Facade removed; use core APIs directly. |
| Particle    | Registry.register                     | Registration with DepKey and metadata.  |
| entangle    | DependencyGraph edge API              | Explicit graph operation.               |
| observe     | Injector.resolve/run                  | Direct resolution.                      |
| SafeField   | Result boundary APIs                  | Core Result and Error types.            |
| Path        | DepKey str                            | Path resolves to canonical str keys.    |
| ScopedCache | ScopeManager cache                    | Scope-aware cache with contextvars.     |

### 6.3 DepKey Policy

DepKey allows Type and str in the same registry:

- TypeKey wraps Type for static typing and injection.
- NameKey wraps canonical str for hierarchical naming and named DI.
- Mixing is allowed only via explicit alias mapping.

Path normalization:

- Path("a", "b", "c") resolves to "a.b.c".
- No implicit conversion from Type to str or vice versa.

### 6.4 Functional Abstractions Policy (IO/State/Reader)

- Core exposes Result and Effect as the only FP abstractions today; no additional monad types or
  runtime layers (ADR-003).
- Computation is a policy wrapper over Effect, not an FP abstraction.
- IO/State/Reader/Writer live in extensions as thin wrappers compiled to Effect.
- Future: core may absorb IO/State/Reader if enterprise adoption and performance checks justify it;
  otherwise keep in di-effect-fp.
- No HKT or typeclass machinery in core (ADR-017); prefer explicit adapters.
- Apply the Rule of Three before promoting an FP abstraction to a shared package.

---

## 7. Core Dependency Policy

Core dependencies are minimal and stable:

- attrs, pyrsistent, pluggy, lazy-object-proxy, typing-extensions
- graphlib backport or networkx for graph operations

Optional dependencies in core are allowed only for plugin integrations, and must degrade to no-op
when missing.

### 7.1 Compatibility Base (di-effect-compat)

Compatibility is extracted into a minimal, stable package:

- backports, map_backend, and shared constants live in di-effect-compat.
- core and stdlib import from `di_effect_compat.*` directly; no re-export layers.
- compat is the only public import path for these symbols.
- import from
  `di_effect_compat.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo,metadata,map_backend,constants}`
  (no root-level re-exports).

---

## 8. Stdlib Scope (di-effect-stdlib)

Stdlib provides utilities not required by the runtime semantics. Core must not depend on stdlib to
avoid circular dependency and inflation.

Recommended stdlib modules:

- casting (type conversion)
- typeguards (runtime type checks)
- config (env + file based config + layered merge helpers)
- logging (structured logging helpers)
- context (contextvars helpers)
- headers (header normalization and extraction helpers)
- strategy registry lives in core (`di_effect_core.policy.strategies`)
- ConfigError lives in core exceptions (ADR-007)
- validation primitives live in di-effect-validators (extension)

Serde stays in core (ADR-026); stdlib logging and config helpers reuse core serde and Result
utilities where needed.

Optional dependency loader lives in core (`di_effect_core.optional.core`); stdlib stays focused on
higher-level utilities. Optional extras include python-dateutil, structlog, python-dotenv, dynaconf,
and pydantic\<2. Validation adapters (pydantic\<2, marshmallow) are in di-effect-validators.

---

## 9. Extension Panorama (Full Ecosystem)

The extension landscape includes 27 packages grouped by tier.

### 9.0 Progress Snapshot (2026-01-31)

> **Section Goal**: Provide a clear delivery snapshot for tiers and packages.

Status legend: **Implemented** (code + tests), **Partial** (tier has at least one delivered
package), **Planned** (not delivered).

#### Foundation Coverage

| Package          | Role               | Status      | Notes                    |
| ---------------- | ------------------ | ----------- | ------------------------ |
| di-effect-compat | Compatibility base | Implemented | Backports + map_backend  |
| di-effect-stdlib | Utilities          | Implemented | Config, logging, casting |

##### Tier Summary

| Tier   | Scope                | Status      | Evidence                                                                                            |
| ------ | -------------------- | ----------- | --------------------------------------------------------------------------------------------------- |
| Tier 1 | Core runtime         | Implemented | di-effect-core                                                                                      |
| Tier 2 | Domain extensions    | Implemented | di-effect-fp, di-effect-data, di-effect-perf, di-effect-async, di-effect-test, di-effect-validators |
| Tier 3 | Integrations         | Implemented | web/db/cloud/stream adapters                                                                        |
| Tier 4 | Advanced extensions  | Implemented | observability + distributed/dataframe/reactive/events/saga                                          |
| Tier 5 | Enterprise scenarios | Implemented | di-effect-orchestration + dataeng/governance/ai/api                                                 |

### 9.1 Tier 1: Core

| Package        | Dependencies                                                    | Responsibility             | Status      |
| -------------- | --------------------------------------------------------------- | -------------------------- | ----------- |
| di-effect-core | attrs, pyrsistent, pluggy, lazy-object-proxy, typing-extensions | Core runtime + Effect + DI | Implemented |

### 9.2 Tier 2: Domain Extensions

| Package                 | Dependencies             | Responsibility        | Core Value                             | Status      |
| ----------------------- | ------------------------ | --------------------- | -------------------------------------- | ----------- |
| di-effect-fp            | core, compat             | FP adapters           | IO/State/Reader/Writer wrappers + laws | Implemented |
| di-effect-data          | core, compat, stdlib, db | Data pipeline DSL     | Pipeline DSL + Reader adapters         | Implemented |
| di-effect-validators    | core, compat             | Validation adapters   | Minimal validation reports + adapters  | Implemented |
| di-effect-perf          | core, compat             | Performance analysis  | Graph stats + caching                  | Implemented |
| di-effect-async         | core, compat             | Async enhancements    | Async scope + concurrency              | Implemented |
| di-effect-test          | core                     | Testing utilities     | Mock injection + fixtures              | Implemented |
| di-effect-cli           | core, compat, stdlib     | CLI helpers           | Rich/typer/tqdm adapters               | Implemented |
| di-effect-text          | core                     | Text helpers          | inflection/humanize adapters           | Implemented |
| di-effect-security      | core, compat             | Security helpers      | bcrypt/pyjwt/crypto adapters           | Implemented |
| di-effect-serialization | core, compat             | Serialization helpers | orjson/msgpack adapters                | Implemented |
| di-effect-system        | core                     | System helpers        | filelock adapter                       | Implemented |
| di-effect-collections   | core                     | Collection helpers    | bidict adapter                         | Implemented |

### 9.3 Tier 3: Integrations

| Package          | Dependencies         | Responsibility        | Core Value                                                                           | Status      |
| ---------------- | -------------------- | --------------------- | ------------------------------------------------------------------------------------ | ----------- |
| di-effect-web    | core, compat, stdlib | Web integration       | Request scope + context builders + framework adapters                                | Implemented |
| di-effect-db     | core, compat, stdlib | DB integration        | Session scope + transaction + Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB connectors | Implemented |
| di-effect-cloud  | core, compat         | Cloud SDK integration | Env credentials + boto3 session/client/resource helpers                              | Implemented |
| di-effect-stream | core, compat, stdlib | Messaging             | Message scope + context builders + Kafka/RabbitMQ adapters                           | Implemented |

### 9.4 Tier 4: Advanced Extensions

| Package                 | Dependencies         | Responsibility      | Core Value                                                  | Status      |
| ----------------------- | -------------------- | ------------------- | ----------------------------------------------------------- | ----------- |
| di-effect-distributed   | core                 | Distributed compute | Dask/Ray client + runtime helpers                           | Implemented |
| di-effect-dataframe     | core                 | Modern data stack   | Pandas/Polars/Arrow helpers + CSV/Parquet/Feather IO        | Implemented |
| di-effect-reactive      | core                 | Reactive streams    | Observable adapters + backpressure                          | Implemented |
| di-effect-observability | core, stdlib, compat | Observability       | OTel + Prometheus + structlog                               | Implemented |
| di-effect-events        | core, compat, db     | Event driven        | Event envelopes + in-memory store + Kafka/Postgres adapters | Implemented |
| di-effect-saga          | core, compat         | Saga orchestration  | Saga execution + compensation                               | Implemented |

### 9.5 Tier 5: Enterprise Scenarios

| Package                 | Dependencies                             | Responsibility       | Core Value                                             | Status      |
| ----------------------- | ---------------------------------------- | -------------------- | ------------------------------------------------------ | ----------- |
| di-effect-orchestration | core, compat, data                       | Workflow engines     | Airflow/Dagster/Prefect                                | Implemented |
| di-effect-dataeng       | core, compat, data, db, cloud, dataframe | Data engineering     | ETL/Quality/BI + platform IO connectors                | Implemented |
| di-effect-governance    | core, compat                             | Data governance      | Lineage/catalog/metrics + DataHub/OpenLineage adapters | Implemented |
| di-effect-ai            | core, compat                             | AI agent integration | LangChain/LlamaIndex/MCP                               | Implemented |
| di-effect-api           | core, compat                             | API service          | gRPC/MCP integration                                   | Implemented |

#### 9.5.1 Platform Verticals (Future Optional)

The data-platform guide introduces finer-grained verticals (io/sql/quality/catalog/lineage/otel).
For now, these map to existing packages (dataeng/governance/observability). Split them out only when
the adapter surface justifies separate packages.

### 9.6 Enterprise Readiness and Infinite Potential

- Stable core contracts enable long-term extension across domains.
- Multi-tenant scope and observability hooks support compliance and audit.
- Tiered packages allow staged adoption in regulated environments.
- The extension topology supports growth into governance, AI, and orchestration.

---

## 10. Observability Package Detail

Package: di-effect-observability

- Hook adapters for core events (dependency resolve, scope enter/exit).
- OpenTelemetry integration (traces, metrics).
- Prometheus exporters.
- Structured logging adapters for structlog.

Core provides hook contracts and data payloads only; the extension owns all exporters and sinks.

---

## 11. Testing Package Detail

Package: di-effect-test

- Mock registry and injector fixtures.
- Result and Effect law checks.
- Concurrency regression tests for thread-safe and async injectors.
- Failure scenario matrix for DI graph cycles, missing deps, and timeouts.

---

## 12. Functional and Data Package Detail

Package: di-effect-fp

- IO/State/Reader/Writer wrappers compiled to core Effect.
- Law checks for adapter correctness (associativity, identity).

Package: di-effect-data

- Pipeline DSL for data workflows; Reader adapters come from di-effect-fp.
- DSL sugar for `extract_step`, `load_step`, `sql_step`, `dolphindb_step` with metadata policy
  registry.
- Serialization hooks; validation integrates via di-effect-validators.

Package: di-effect-dataframe

- Pandas/Polars/Arrow integration, zero-copy processing, CSV/Parquet/Feather IO.

Package: di-effect-dataeng

- ETL workflows, data quality checks, BI integration, time-series systems.
- Platform IO connectors (RDBMS/Redis/object store) for data-platform pipelines.

---

## 13. Monorepo Layout

Suggested layout:

```text
packages/
  di-effect-core/
  di-effect-stdlib/
  di-effect-data/
  di-effect-validators/
  di-effect-async/
  di-effect-test/
  di-effect-observability/
  ... (other extensions)
docs/
examples/
tests/
scripts/ (see guides/reference/05_RUNBOOK_REGISTRY.md)
```

Core documentation embeds final design documents under docs/ for SSOT.

---

## 14. Versioning and Release

Recommended approach:

- Unified version across packages in early phases.
- Allow independent versions after stability.

Release flow:

1. Lint and type check per package.
2. Unit tests per package.
3. Integration tests for tier 3+ packages.
4. Publish core first, then extensions.

---

## 15. Migration guidance

Mapping guideline:

- Runtime + semantics -> di-effect-core
- Utilities -> di-effect-stdlib
- Field functionality -> di-effect-core contracts (no facade)
- Prior effect variants -> deprecated or moved to experimental/compat package

Compatibility policy:

- No re-export shims. Migrations update import paths directly to the owning package (for example
  `di_effect_compat.*`).

---

## 16. Risk Register

| Risk                   | Impact                           | Mitigation                           |
| ---------------------- | -------------------------------- | ------------------------------------ |
| Core bloat             | Slower startup, larger footprint | Enforce stdlib split and extensions  |
| DepKey confusion       | Mis-registered deps              | Explicit alias mapping rules         |
| Scope semantics drift  | Runtime bugs                     | ADR update + tests for session scope |
| Observability coupling | Hidden deps                      | Keep exporters in extension packages |
| Compat sprawl          | Extra package overhead           | Keep compat minimal and stable       |

---

## 17. Expert Committee Review (Summary)

- **Review date**: 2026-01-25
- **Format**: Architecture committee paper review Committee:
- Core architect (DI/Effect)
- Runtime engineer (concurrency)
- Platform engineer (observability)
- Data engineer (data stack)
- QA lead (testing strategy)

Findings:

- Approved five-layer core boundary as sole runtime engine.
- Approved Field capability absorption into core contracts (no facade).
- Rejected core dependency on stdlib (avoid cycles).
- Required explicit DepKey policy with wrappers and alias rules.
- Required SESSION scope ADR update and tests.
- Required HybridCache to be optional and performance-gated.
- Required compat package to avoid core-stdlib coupling.

Optimizations applied:

- Added DepKey policy section.
- Added prior Field-to-core mapping table (migration only).
- Clarified stdlib boundary and compat option.
- Expanded extension panorama with responsibilities.
- Added risk register and testing detail.

Open review items:

- None (HybridCache activation policy implemented in di-effect-perf).

---

## 18. Multi-Agent Coordination Roadmap

> **Section Goal**: Define the staged rollout for cross-provider, unattended agent coordination.

Phase 1 (Shared State + Identity):

- Enforce unique `AGENT_ID` per agent (`<provider>-<session>`).
- Require `AGENTS_DIR` for shared storage and consistent locks.
- Standardize heartbeats with provider/model/capabilities metadata.

Phase 2 (Task Intake + Scoring):

- Route work through ACP-2 tasks with explicit scope/priority/files.
- Enforce scoring via `.config/tooling/agents/score.toml`.
- Capture file overlap via `--files-from-git` by default.

Phase 3 (Autopilot + Watch):

- Deploy `watch --daemon` per agent for heartbeat + board refresh.
- Use `autopilot --json-lines` for machine-readable telemetry.
- Auto-release idle claims with policy-configured thresholds.

Phase 4 (Git Automation + Safety):

- Default `branch_strategy=agent` with `git.lock` serialization.
- Enable unattended inclusion via `auto_include_unrelated` and `auto_include_untracked`
  (or `allow_untracked`).
- Enforce `max_files`/`max_lines` to keep commits bounded.

Phase 5 (Cross-Provider Compatibility):

- Normalize file paths to forward slashes in task metadata.
- Standardize JSONL output for automation integrations.
- Keep `events.log` as SSOT across providers (Codex/Claude/etc.).

Phase 6 (Testing + Hardening):

- Add integration tests for claim overlap, stale takeover, and git guardrails.
- Add smoke tests for `autopilot` and `commit --plan --json`.

---

## 19. Open Decisions

1. None (HybridCache activation thresholds implemented; see di_effect_perf.caching.policy).

---

## 20. Next Actions

> **Section Goal**: Identify remaining delivery gaps after core completion.

- Track progress in [04_FULL_PICTURE_PROGRESS.md](04_FULL_PICTURE_PROGRESS.md) and keep it aligned
  with 00_02/00_03.
- Publish packages (v0.3.0 artifacts pending).
- Publish extension compatibility matrix and support policy.
- Enforce tier dependency boundaries (automated gate against this plan).
- Deepen compile/cache profiling for hot paths and lock-free read paths.
- Normalize observability semantics across tiers (labels, metrics, trace fields).
- Consolidate dev tooling into cross-platform scripts with single-command flows.
- Expand migration/enterprise guidance with concrete roll-out templates.
- Maintain data-platform Stage 1 evidence (multi-source fusion + CDC/PIT PoCs) with smoke tests and
  Allure metadata.

---

## 21. Execution Roadmap (Stages 0-5)

Moved to [05_ECOSYSTEM_PLAN_APPENDIX.md](05_ECOSYSTEM_PLAN_APPENDIX.md).
