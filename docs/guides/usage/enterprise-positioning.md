# Enterprise Positioning and Infinite Extensibility - Matured View

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Scope**: di-effect-core
- **Reference map**: [Usage Guides Index](README.md)

## Purpose

Consolidate the mature, stable opinions from final planning discussions into a single reference.

---

## Positioning Anchor

di-effect-core is positioned as an **enterprise-grade framework kernel** with a **10+ year
horizon**. The design favors:

- **Completeness over minimalism**: cover enterprise scenarios without leaving critical gaps to user
  code.
- **Governance over ad-hoc freedom**: enforce stable contracts and best practices across teams.
- **Long-term evolution over short-term convenience**: preserve compatibility and upgrade paths.
- **Observability and compliance readiness**: tracing, audit, and safety are first-class.
- **Infinite extensibility**: core abstractions must be stable while extension surfaces remain
  open-ended.

---

## Architecture View Model - Two Views, One System

### User View - 3-Level Abstraction

| Level       | Role                  | Responsibility                           |
| ----------- | --------------------- | ---------------------------------------- |
| Effect      | Pure composition      | Define computations without side effects |
| Computation | Policy wrapper        | Attach metadata, hooks, and policies     |
| Injector    | Runtime orchestration | Build context and execute                |

This view is for application developers and onboarding materials.

### Design View - 5-Layer Core

| Layer   | Responsibility        | Core Components           |
| ------- | --------------------- | ------------------------- |
| Layer 0 | Type foundation       | Result[E, T]              |
| Layer 1 | Composition           | Effect[R, E, T]           |
| Layer 2 | Policy wrapper        | Computation[R, E, T]      |
| Layer 3 | Dependency management | Registry, Provider, Scope |
| Layer 4 | Runtime execution     | Injector                  |

**Key note**: Functor/Applicative/Monad capabilities are expressed inside Effect, not as separate
public layers.

---

## Infinite Extensibility Anchor: Computation

Computation is the **enterprise extension anchor**. It keeps Effect pure while enabling future
expansion without changing core semantics.

### Extension Surface Map

| Extension Domain   | Attachment Point | Enterprise Purpose      | Examples                        |
| ------------------ | ---------------- | ----------------------- | ------------------------------- |
| Metadata           | Computation      | Ownership, SLA, cost    | tags, ownership.team, sla.\*    |
| Hooks              | Computation      | Observability and audit | compile/execute hooks           |
| Policies           | Computation      | Resilience control      | retry, timeout, fallback        |
| Constraints        | Computation      | Security and compliance | quotas, permissions             |
| Optimization hints | Computation      | Performance tuning      | cacheable, parallelizable       |
| Serialization      | Computation      | Remote execution        | export, graph storage           |
| Versioning         | Computation      | Long-term evolution     | schema version, migration hooks |

### Why Effect Must Stay Pure

- Effect represents **pure composition** and must not depend on runtime or DI.
- All enterprise concerns attach to Computation, which is **non-executing** and **descriptive**.
- This separation allows **extension without contamination** of core algebraic laws.

---

## Boundary and Terminology Discipline

Clear naming and boundaries prevent cross-layer confusion.

### Dependency vs Context

- **dep**: dependency declarations on Computation (type-level).
- **ctx**: runtime context passed to Effect (value-level).
- **resolved_dependencies**: resolved dependency values inside Injector (runtime collection).

These terms are distinct and must not be collapsed.

### Error Boundaries

- **Framework errors** (misconfiguration, cycles) are **exceptions** and fail fast.
- **Business errors** are **Result[E, T]** values and compose normally.

This two-level model is intentional and should remain explicit
([ADR-028](../../decisions/adr/accepted/adr-028-error-channel-policy.md)).

---

## Enterprise Evolution Rules

To preserve infinite extensibility, the core must remain stable while extension points evolve.

1. **SSOT for semantics**: Result, Effect, and Computation contracts are single-source.
1. **Backward compatibility**: extension points are additive; breaking changes require major version
   policy.
1. **Governed plugins**: hooks and policies are opt-in, versioned, and audited.
1. **Observability as default**: tracing and metrics attach at Computation, not Effect.

---

## Adoption Pattern - Functional Core, Policy Wrapper, Imperative Shell

The recommended enterprise integration pattern is:

- **Functional core**: Effect + Result are pure and testable.
- **Policy wrapper**: Computation carries metadata/policy/hooks and remains descriptive.
- **Imperative shell**: Injector executes, integrates I/O, and applies policies.

This preserves FP correctness while meeting enterprise operational needs.

---

## Scenario-Driven Extension Backlog - Out of Core 1.x

Scenario analysis surfaced several high-value capabilities that do not belong in the 1.x core kernel
and should remain extension-level or future ADR topics:

- Async hook execution: pluggy is synchronous; core hooks stay sync in 1.x, async dispatch is a
  future extension.
- Context propagation helpers: rely on contextvars and hook payloads or Result.tracing_context; no
  DIContext helper in core.
- Injector configuration serialization: distributed execution should serialize Computation/graphs;
  injector config serialization belongs to extensions.
- Batch or bulk resolution APIs: sync path stays deterministic per
  [ADR-014](../../decisions/adr/accepted/adr-014-parallel-resolution.md); batching belongs in
  AsyncInjector wrappers or domain extensions.

These items guide ecosystem planning without changing core semantics.

---

## Matured Decisions Summary

- di-effect-core is an **enterprise-grade kernel** with long-term evolution as a primary goal.
- **Computation is not redundant**; it is the extensibility anchor.
- **3-level user view and 5-layer design view** coexist without conflict.
- **Naming and boundaries** (dep/ctx/resolved_dependencies, Result[E, T]) are required for clarity.
- **Infinite extensibility** is achieved by stable core + open-ended extension surfaces.

---

## Application-Layer Minimization Patterns - SSOT

Goal: reduce app-layer code without sacrificing testability, debuggability, determinism, or
performance. These patterns are composition-first and extension-friendly; they do not add core
runtime layers.

Non-negotiables:

- No hidden global state; no auto-scan or implicit registration.
- Explicit error boundary: Result for business errors; exceptions for framework errors.
- Optional dependencies are lazy and isolated
  ([ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md)).
- Performance claims are validated; hot paths stay minimal.

### Registry Module Packs - Explicit Registration

- Mechanism: `register_`domain`(registry)` with explicit `registry.register`.
- Reuse: share packs across services; fewer per-app registrations.
- Constraints: no import side effects; deterministic order; no auto-discovery.
- ADR links: [ADR-006](../../decisions/adr/accepted/adr-006-constructor-injection.md),
  [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md),
  [ADR-031](../../decisions/adr/accepted/adr-031-field-capability-absorption.md).
- Example: [APP-MODULE-001](application-patterns.md#registry-module-packs).

### Typed Config Adapter Boundary

- Mechanism: config adapter produces typed `Config`; DI injects `Config` only.
- Reuse: centralized parsing/validation; no raw env dicts in app code.
- Constraints: parsing stays outside core; no custom parser in core.
- ADR links: [ADR-021](../../decisions/adr/accepted/adr-021-config-dsl-syntax-sugar.md),
  [ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md).
- Example: [APP-CONFIG-001](application-patterns.md#typed-config-adapter-boundary).

### DepKey Alias Map - TypeKey \<-> NameKey

- Mechanism: explicit alias map; no implicit conversion.
- Reuse: stable identity and naming; less glue code.
- Constraints: alias map centralized; Path -> NameKey for hierarchy.
- ADR links: [ADR-030](../../decisions/adr/accepted/adr-030-dependency-key-policy.md),
  [ADR-031](../../decisions/adr/accepted/adr-031-field-capability-absorption.md).
- Example: [APP-ALIAS-001](application-patterns.md#depkey-alias-map---typekey---namekey).

### Provider Templates + Lifecycle Protocol

- Mechanism: provider templates honoring `__post_init__` / `__pre_destroy__`.
- Reuse: consistent init/cleanup for shared infra.
- Constraints: composition over inheritance.
- ADR links: [ADR-005](../../decisions/adr/accepted/adr-005-scope-abstraction.md),
  [ADR-006](../../decisions/adr/accepted/adr-006-constructor-injection.md).
- Example: [APP-PROVIDER-001](application-patterns.md#provider-template--lifecycle-protocol).

### Result Pipelines for Business Flow

- Mechanism: `Result.map/flat_map/ensure/map_error` instead of try/except ladders.
- Reuse: fewer per-service handlers; deterministic business flow.
- Constraints: framework errors remain exceptions.
- ADR links: [ADR-023](../../decisions/adr/accepted/adr-023-result-type-definition.md),
  [ADR-028](../../decisions/adr/accepted/adr-028-error-channel-policy.md).
- Example: [APP-RESULT-001](application-patterns.md#result-pipeline-composition).

### Data-Only Diagnostics + Hooks

- Mechanism: core emits hooks and returns data; formatting/export in extensions.
- Reuse: consistent debug signals without app glue.
- Constraints: no printing in core; hook payloads follow
  [ADR-027](../../decisions/adr/accepted/adr-027-hook-contracts.md).
- ADR links: [ADR-011](../../decisions/adr/accepted/adr-011-observability-strategy.md),
  [ADR-027](../../decisions/adr/accepted/adr-027-hook-contracts.md).
- Example: [APP-HOOKS-001](application-patterns.md#data-only-hooks-for-debugging).

### Registry Composition + Environment Overlays

- Mechanism: base registrations + explicit overlays via `override=True`.
- Reuse: environment-specific code stays small and deterministic.
- Constraints: explicit override order; no hidden mutation.
- ADR links: [ADR-005](../../decisions/adr/accepted/adr-005-scope-abstraction.md),
  [ADR-013](../../decisions/adr/accepted/adr-013-progressive-compilation.md).
- Example: [APP-OVERLAY-001](application-patterns.md#registry-overlays---environmenttest).

### Progressive Compilation + Optional GlobalCache

- Mechanism: reuse compiled plans via registry versioning; optional GlobalCache overlay.
- Reuse: centralized performance gains; no app-level micro-optimizations.
- Constraints: GlobalCache optional; HybridCache lives in extensions.
- ADR links: [ADR-013](../../decisions/adr/accepted/adr-013-progressive-compilation.md),
  [ADR-016](../../decisions/adr/accepted/adr-016-global-cache.md).
- Example:
  [Compilation Optimization and
  Caching][guide-lifecycle-and-diagnostics-compilation-optimization-and-caching]
  (compilation/cache; no app code required).

### Extension Adapters - Optional Integrations

- Mechanism: adapters live in extensions; optional dependencies are lazy-loaded.
- Reuse: standard adapter glue for external systems.
- Constraints: no core dependency on extensions; explicit adapter contracts.
- ADR links: [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md),
  [ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md),
  [ADR-035](../../decisions/adr/accepted/adr-035-orchestration-adapter-contract.md).
- Example: [APP-ADAPTER-001](application-patterns.md#optional-adapter-skeleton---extension-only).

### Core DSL Decorators - di.py

- Mechanism: `@di.register`, `@di.injectable` (Result-returning), and `@di.pure` (pure).
- Reuse: consistent registration syntax; less boilerplate.
- Constraints: still explicit; no auto-scan.
- ADR links: [ADR-006](../../decisions/adr/accepted/adr-006-constructor-injection.md).
- Example: [BASIC-DI-001](code-examples.md#core-concepts).

### Test Harness Packs

- Mechanism: shared `build_test_injector()` helper + override packs.
- Reuse: consistent unit/integration setup.
- Constraints: isolation by default; no shared global injector.
- ADR links: [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md),
  [ADR-013](../../decisions/adr/accepted/adr-013-progressive-compilation.md).
- Example: [APP-TEST-001](application-patterns.md#test-harness-pack).

### Extension Pipeline DSL - Code-as-Config

- Mechanism: PipelineSpec/StepSpec compile to core constructs (extension-only).
- Reuse: minimal app code for orchestration and governance flows.
- Constraints: deterministic export ordering + parity tests.
- ADR links: [ADR-034](../../decisions/adr/accepted/adr-034-pipeline-dsl-specification.md),
  [ADR-035](../../decisions/adr/accepted/adr-035-orchestration-adapter-contract.md).
- Example: [Data Platform Overview](../data-platform/README.md#data-platform---overview).

### Package Capability Reuse - No Bespoke Frameworks

- Mechanism: reuse curated packages from [`pyproject.toml`](../../../pyproject.toml).
- Reuse: standard retry/cache/logging/metrics across services.
- Constraints: no core dependency inflation; optional dependencies lazy; use stdlib and admitted
  optional packages through canonical boundaries.
- ADR links: [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md),
  [ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md),
  [ADR-008](../../decisions/adr/accepted/adr-008-backports-integration.md) for retired
  runtime-backport context.
- Example:
  [APP-REUSE-001][guide-application-patterns-package-capability-reuse-curated-dependencies].

### Provider Manifest - Data-Driven Registration

- Mechanism: declare `ProviderSpec` entries; register in a small loop.
- Reuse: diff-friendly registration data; reusable across services.
- Constraints: explicit ordering; no auto-discovery.
- ADR links: [ADR-006](../../decisions/adr/accepted/adr-006-constructor-injection.md),
  [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md),
  [ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md).
- Example:
  [APP-MANIFEST-001][guide-application-patterns-provider-manifest-data-driven-registration].

### Hook Packs - Single Registration

- Mechanism: group hookimpls into one plugin object.
- Reuse: cross-cutting diagnostics without per-service glue.
- Constraints: explicit registration; exporters live in extensions.
- ADR links: [ADR-011](../../decisions/adr/accepted/adr-011-observability-strategy.md),
  [ADR-027](../../decisions/adr/accepted/adr-027-hook-contracts.md),
  [ADR-015](../../decisions/adr/accepted/adr-015-opentelemetry.md),
  [ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md).
- Example: [APP-HOOK-PACK-001](application-patterns.md#hook-pack---single-registration).

### Bootstrap Blueprint - Explicit Assembly

- Mechanism: compose Config + Manifest + HookPack in one assembly function.
- Reuse: one-line bootstrap; test builds reuse with overrides.
- Constraints: app/extension code only; no core facade; no implicit scanning.
- ADR links: [ADR-006](../../decisions/adr/accepted/adr-006-constructor-injection.md),
  [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md),
  [ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md),
  [ADR-013](../../decisions/adr/accepted/adr-013-progressive-compilation.md).
- Example: [APP-BOOT-001](application-patterns.md#bootstrap-blueprint---explicit-assembly).

### Declarative SystemSpec - Composition Root

- Mechanism: immutable spec data; explicit merge; compile to Injector.
- Reuse: one diffable assembly artifact; overlays are data-only.
- Constraints: spec is pure data; compile is explicit; no implicit scanning or global mutation.
- ADR links: [ADR-006](../../decisions/adr/accepted/adr-006-constructor-injection.md),
  [ADR-013](../../decisions/adr/accepted/adr-013-progressive-compilation.md),
  [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md),
  [ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md),
  [ADR-027](../../decisions/adr/accepted/adr-027-hook-contracts.md).
- Example:
  [APP-SPEC-001][guide-system-spec-and-pipeline-patterns-declarative-systemspec-composition-root].

### Spec Validation and Diagnostics - Deterministic Checks

- Mechanism: pre-compile checks for duplicates, override misuse, required keys, invalid scope,
  non-callable providers, invalid version token.
- Reuse: fewer runtime surprises; CI gating with zero runtime overhead.
- Constraints: data-only; explicit opt-in; framework errors remain exceptions.
- ADR links: [ADR-007](../../decisions/adr/accepted/adr-007-exceptions-implementation.md),
  [ADR-013](../../decisions/adr/accepted/adr-013-progressive-compilation.md),
  [ADR-028](../../decisions/adr/accepted/adr-028-error-channel-policy.md),
  [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md).
- Example: CODE_EXAMPLES `APP-SPEC-VALID-001`.
- Checklist: duplicate without override; override without base; missing required; invalid scope
  (SPEC_ERR_INVALID_SCOPE); non-callable (SPEC_ERR_NON_CALLABLE); invalid version
  (SPEC_ERR_INVALID_VERSION, spec.version must be non-empty string).
- Profiles: base (all checks), CI (required keys + fail fast), runtime (diagnostics only).

**Continued**:

- Codes: `spec.*` stable for CI; SpecIssue {code, message} recommended; extra fields allowed but
  must not change code semantics.
- Diagnostics: [APP-SPEC-ISSUE-001][example-specissue-diagnostic] (filter/format).

### Spec Packs - Pure Data Composition

- Mechanism: reusable `SystemSpec` builders that return pure data.
- Reuse: compose specs instead of calling register repeatedly.
- Constraints: deterministic builders; explicit composition order; no implicit scanning.
- ADR links: [ADR-006](../../decisions/adr/accepted/adr-006-constructor-injection.md),
  [ADR-013](../../decisions/adr/accepted/adr-013-progressive-compilation.md),
  [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md),
  [ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md).
- Example: [APP-SPEC-PACK-001][guide-system-spec-and-pipeline-patterns-spec-pack-builder-pure-data].

### Spec Composition Order - Base -> Env -> Test

- Mechanism: explicit merge order; subsequent specs override earlier ones.
- Reuse: tiny env/test overlays; deterministic assembly.
- Constraints: order is explicit and documented; no implicit precedence.
- ADR links: [ADR-013](../../decisions/adr/accepted/adr-013-progressive-compilation.md),
  [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md),
  [ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md).
- Example: [APP-SPEC-MERGE-001][example-spec-merge].

### Spec Fingerprint + Injector Cache

- Mechanism: compute a deterministic spec fingerprint; cache compiled injectors by fingerprint.
- Reuse: fast bootstrap across tests/tenants; avoids repeated assembly.
- Constraints: cache store is caller-owned; fingerprint includes stable provider identity and an
  explicit spec version token; invalidate on spec change.
- ADR links: [ADR-013](../../decisions/adr/accepted/adr-013-progressive-compilation.md),
  [ADR-020](../../decisions/adr/accepted/adr-020-enterprise-architecture.md).
- Example: [APP-SPEC-HASH-001][example-spec-hash].

[example-spec-hash]: application-patterns/system-spec-and-pipeline-patterns.md#spec-fingerprint-and-injector-cache---minimal-example
[example-spec-merge]: application-patterns/system-spec-and-pipeline-patterns.md#spec-composition-order---base---env---test
[example-specissue-diagnostic]: application-patterns/system-spec-and-pipeline-patterns.md#specissue-filter-and-format---minimal-example
[guide-application-patterns-package-capability-reuse-curated-dependencies]: application-patterns.md#package-capability-reuse---curated-dependencies
[guide-application-patterns-provider-manifest-data-driven-registration]: application-patterns.md#provider-manifest---data-driven-registration
[guide-lifecycle-and-diagnostics-compilation-optimization-and-caching]: ../../architecture/lifecycle-and-diagnostics.md#compilation-optimization-and-caching
[guide-system-spec-and-pipeline-patterns-declarative-systemspec-composition-root]: application-patterns/system-spec-and-pipeline-patterns.md#declarative-systemspec---composition-root
[guide-system-spec-and-pipeline-patterns-spec-pack-builder-pure-data]: application-patterns/system-spec-and-pipeline-patterns.md#spec-pack-builder---pure-data
