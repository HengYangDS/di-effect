# Enterprise Positioning and Infinite Extensibility - Matured View

- **Last Updated**: 2026-01-26
- **Scope**: di-effect-core
- **Purpose**: Consolidate the mature, stable opinions from final planning discussions into a single reference.
- **Status**: Active
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## 1. Positioning Anchor

di-effect-core is positioned as an **enterprise-grade framework kernel** with a **10+ year horizon**. The design favors:

- **Completeness over minimalism**: cover enterprise scenarios without leaving critical gaps to user code.
- **Governance over ad-hoc freedom**: enforce stable contracts and best practices across teams.
- **Long-term evolution over short-term convenience**: preserve compatibility and upgrade paths.
- **Observability and compliance readiness**: tracing, audit, and safety are first-class.
- **Infinite extensibility**: core abstractions must be stable while extension surfaces remain open-ended.

______________________________________________________________________

## 2. Architecture View Model - Two Views, One System

### 2.1 User View - 3-Level Abstraction

| Level       | Role                  | Responsibility                           |
| ----------- | --------------------- | ---------------------------------------- |
| Effect      | Pure composition      | Define computations without side effects |
| Computation | Policy wrapper        | Attach metadata, hooks, and policies     |
| Injector    | Runtime orchestration | Build context and execute                |

This view is for application developers and onboarding materials.

### 2.2 Design View - 5-Layer Core

| Layer   | Responsibility        | Core Components           |
| ------- | --------------------- | ------------------------- |
| Layer 0 | Type foundation       | Result[E, T]              |
| Layer 1 | Composition           | Effect[R, E, T]           |
| Layer 2 | Policy wrapper        | Computation[R, E, T]      |
| Layer 3 | Dependency management | Registry, Provider, Scope |
| Layer 4 | Runtime execution     | Injector                  |

**Key note**: Functor/Applicative/Monad capabilities are expressed inside Effect, not as separate public layers.

______________________________________________________________________

## 3. Infinite Extensibility Anchor: Computation

Computation is the **enterprise extension anchor**. It keeps Effect pure while enabling future expansion without changing core semantics.

### 3.1 Extension Surface Map

| Extension Domain   | Attachment Point | Enterprise Purpose      | Examples                        |
| ------------------ | ---------------- | ----------------------- | ------------------------------- |
| Metadata           | Computation      | Ownership, SLA, cost    | tags, ownership.team, sla.\*    |
| Hooks              | Computation      | Observability and audit | compile/execute hooks           |
| Policies           | Computation      | Resilience control      | retry, timeout, fallback        |
| Constraints        | Computation      | Security and compliance | quotas, permissions             |
| Optimization hints | Computation      | Performance tuning      | cacheable, parallelizable       |
| Serialization      | Computation      | Remote execution        | export, graph storage           |
| Versioning         | Computation      | Long-term evolution     | schema version, migration hooks |

### 3.2 Why Effect Must Stay Pure

- Effect represents **pure composition** and must not depend on runtime or DI.
- All enterprise concerns attach to Computation, which is **non-executing** and **descriptive**.
- This separation allows **extension without contamination** of core algebraic laws.

______________________________________________________________________

## 4. Boundary and Terminology Discipline

Clear naming and boundaries prevent cross-layer confusion.

### 4.1 Dependency vs Context

- **dep**: dependency declarations on Computation (type-level).
- **ctx**: runtime context passed to Effect (value-level).
- **resolved_dependencies**: resolved dependency values inside Injector (runtime collection).

These terms are distinct and must not be collapsed.

### 4.2 Error Boundaries

- **Framework errors** (misconfiguration, cycles) are **exceptions** and fail fast.
- **Business errors** are **Result[E, T]** values and compose normally.

This two-level model is intentional and should remain explicit (ADR-028).

______________________________________________________________________

## 5. Enterprise Evolution Rules

To preserve infinite extensibility, the core must remain stable while extension points evolve.

1. **SSOT for semantics**: Result, Effect, and Computation contracts are single-source.
1. **Backward compatibility**: extension points are additive; breaking changes require major version policy.
1. **Governed plugins**: hooks and policies are opt-in, versioned, and audited.
1. **Observability as default**: tracing and metrics attach at Computation, not Effect.

______________________________________________________________________

## 6. Adoption Pattern - Functional Core, Policy Wrapper, Imperative Shell

The recommended enterprise integration pattern is:

- **Functional core**: Effect + Result are pure and testable.
- **Policy wrapper**: Computation carries metadata/policy/hooks and remains descriptive.
- **Imperative shell**: Injector executes, integrates I/O, and applies policies.

This preserves FP correctness while meeting enterprise operational needs.

______________________________________________________________________

## 7. Scenario-Driven Extension Backlog - Out of Core 1.x

Scenario analysis surfaced several high-value capabilities that do not belong in the 1.x core kernel and should remain extension-level or future ADR topics:

- Async hook execution: pluggy is synchronous; core hooks stay sync in 1.x, async dispatch is a future extension.
- Context propagation helpers: rely on contextvars and hook payloads or Result.tracing_context; no DIContext helper in core.
- Injector configuration serialization: distributed execution should serialize Computation/graphs; injector config serialization belongs to extensions.
- Batch or bulk resolution APIs: sync path stays deterministic per ADR-014; batching belongs in AsyncInjector wrappers or domain extensions.

These items guide ecosystem planning without changing core semantics.

______________________________________________________________________

## 8. Matured Decisions Summary

- di-effect-core is an **enterprise-grade kernel** with long-term evolution as a primary goal.
- **Computation is not redundant**; it is the extensibility anchor.
- **3-level user view and 5-layer design view** coexist without conflict.
- **Naming and boundaries** (dep/ctx/resolved_dependencies, Result[E, T]) are required for clarity.
- **Infinite extensibility** is achieved by stable core + open-ended extension surfaces.

______________________________________________________________________

## 9. Application-Layer Minimization Patterns - SSOT

Goal: reduce app-layer code without sacrificing testability, debuggability, determinism, or performance.
These patterns are composition-first and extension-friendly; they do not add core runtime layers.

Non-negotiables:

- No hidden global state; no auto-scan or implicit registration.
- Explicit error boundary: Result for business errors; exceptions for framework errors.
- Optional dependencies are lazy and isolated (ADR-025).
- Performance claims are validated; hot paths stay minimal.

### 9.1 Registry Module Packs - Explicit Registration

- Mechanism: `register_<domain>(registry)` with explicit `registry.register`.
- Reuse: share packs across services; fewer per-app registrations.
- Constraints: no import side effects; deterministic order; no auto-discovery.
- ADR links: ADR-006, ADR-020, ADR-031.
- Example: CODE_EXAMPLES `APP-MODULE-001`.

### 9.2 Typed Config Adapter Boundary

- Mechanism: config adapter produces typed `Config`; DI injects `Config` only.
- Reuse: centralized parsing/validation; no raw env dicts in app code.
- Constraints: parsing stays outside core; no custom parser in core.
- ADR links: ADR-021, ADR-025.
- Example: CODE_EXAMPLES `APP-CONFIG-001`.

### 9.3 DepKey Alias Map - TypeKey \<-> NameKey

- Mechanism: explicit alias map; no implicit conversion.
- Reuse: stable identity and naming; less glue code.
- Constraints: alias map centralized; Path -> NameKey for hierarchy.
- ADR links: ADR-030, ADR-031.
- Example: CODE_EXAMPLES `APP-ALIAS-001`.

### 9.4 Provider Templates + Lifecycle Protocol

- Mechanism: provider templates honoring `__post_init__` / `__pre_destroy__`.
- Reuse: consistent init/cleanup for shared infra.
- Constraints: composition over inheritance.
- ADR links: ADR-005, ADR-006.
- Example: CODE_EXAMPLES `APP-PROVIDER-001`.

### 9.5 Result Pipelines for Business Flow

- Mechanism: `Result.map/flat_map/ensure/map_error` instead of try/except ladders.
- Reuse: fewer per-service handlers; deterministic business flow.
- Constraints: framework errors remain exceptions.
- ADR links: ADR-023, ADR-028.
- Example: CODE_EXAMPLES `APP-RESULT-001`.

### 9.6 Data-Only Diagnostics + Hooks

- Mechanism: core emits hooks and returns data; formatting/export in extensions.
- Reuse: consistent debug signals without app glue.
- Constraints: no printing in core; hook payloads follow ADR-027.
- ADR links: ADR-011, ADR-027.
- Example: CODE_EXAMPLES `APP-HOOKS-001`.

### 9.7 Registry Composition + Environment Overlays

- Mechanism: base registrations + explicit overlays via `override=True`.
- Reuse: environment-specific code stays small and deterministic.
- Constraints: explicit override order; no hidden mutation.
- ADR links: ADR-005, ADR-013.
- Example: CODE_EXAMPLES `APP-OVERLAY-001`.

### 9.8 Progressive Compilation + Optional GlobalCache

- Mechanism: reuse compiled plans via registry versioning; optional GlobalCache overlay.
- Reuse: centralized performance gains; no app-level micro-optimizations.
- Constraints: GlobalCache optional; HybridCache lives in extensions.
- ADR links: ADR-013, ADR-016.
- Example: core/04/01_COMPILATION_CACHE.md (no app code required).

### 9.9 Extension Adapters - Optional Integrations

- Mechanism: adapters live in extensions; optional dependencies are lazy-loaded.
- Reuse: standard adapter glue for external systems.
- Constraints: no core dependency on extensions; explicit adapter contracts.
- ADR links: ADR-020, ADR-025, ADR-035.
- Example: CODE_EXAMPLES `APP-ADAPTER-001`.

### 9.10 Core DSL Decorators - di.py

- Mechanism: `@di.register`, `@di.injectable` (Result-returning), and `@di.pure` (pure).
- Reuse: consistent registration syntax; less boilerplate.
- Constraints: still explicit; no auto-scan.
- ADR links: ADR-006.
- Example: CODE_EXAMPLES `BASIC-DI-001`.

### 9.11 Test Harness Packs

- Mechanism: shared `build_test_injector()` helper + override packs.
- Reuse: consistent unit/integration setup.
- Constraints: isolation by default; no shared global injector.
- ADR links: ADR-020, ADR-013.
- Example: CODE_EXAMPLES `APP-TEST-001`.

### 9.12 Extension Pipeline DSL - Code-as-Config

- Mechanism: PipelineSpec/StepSpec compile to core constructs (extension-only).
- Reuse: minimal app code for orchestration and governance flows.
- Constraints: deterministic export ordering + parity tests.
- ADR links: ADR-034, ADR-035.
- Example: guides/data-platform/README.md.

### 9.13 Package Capability Reuse - No Bespoke Frameworks

- Mechanism: reuse curated packages from `pyproject.toml`.
- Reuse: standard retry/cache/logging/metrics across services.
- Constraints: no core dependency inflation; optional dependencies lazy; use compat/backports.
- ADR links: ADR-020, ADR-025, ADR-008.
- Example: CODE_EXAMPLES `APP-REUSE-001`.

### 9.14 Provider Manifest - Data-Driven Registration

- Mechanism: declare `ProviderSpec` entries; register in a small loop.
- Reuse: diff-friendly registration data; easy to share.
- Constraints: explicit ordering; no auto-discovery.
- ADR links: ADR-006, ADR-020, ADR-025.
- Example: CODE_EXAMPLES `APP-MANIFEST-001`.

### 9.15 Hook Packs - Single Registration

- Mechanism: group hookimpls into one plugin object.
- Reuse: cross-cutting diagnostics without per-service glue.
- Constraints: explicit registration; exporters live in extensions.
- ADR links: ADR-011, ADR-027, ADR-015, ADR-025.
- Example: CODE_EXAMPLES `APP-HOOK-PACK-001`.

### 9.16 Bootstrap Blueprint - Explicit Assembly

- Mechanism: compose Config + Manifest + HookPack in one assembly function.
- Reuse: one-line bootstrap; test builds reuse with overrides.
- Constraints: app/extension code only; no core facade; no implicit scanning.
- ADR links: ADR-006, ADR-020, ADR-025, ADR-013.
- Example: CODE_EXAMPLES `APP-BOOT-001`.

### 9.17 Declarative SystemSpec - Composition Root

- Mechanism: immutable spec data; explicit merge; compile to Injector.
- Reuse: one diffable assembly artifact; overlays are data-only.
- Constraints: spec is pure data; compile is explicit; no implicit scanning or global mutation.
- ADR links: ADR-006, ADR-013, ADR-020, ADR-025, ADR-027.
- Example: CODE_EXAMPLES `APP-SPEC-001`.

### 9.18 Spec Validation and Diagnostics - Deterministic Checks

- Mechanism: pre-compile checks for duplicates, override misuse, required keys, invalid scope, non-callable providers, invalid version token.
- Reuse: fewer runtime surprises; CI gating with zero runtime overhead.
- Constraints: data-only; explicit opt-in; framework errors remain exceptions.
- ADR links: ADR-007, ADR-013, ADR-028, ADR-020.
- Example: CODE_EXAMPLES `APP-SPEC-VALID-001`.
- Checklist: duplicate without override; override without base; missing required; invalid scope (SPEC_ERR_INVALID_SCOPE); non-callable (SPEC_ERR_NON_CALLABLE); invalid version (SPEC_ERR_INVALID_VERSION, spec.version must be non-empty string).
- Profiles: base (all checks), CI (required keys + fail fast), runtime (diagnostics only).

**Continued**:

- Codes: `spec.*` stable for CI; SpecIssue {code, message} recommended; extra fields allowed but must not change code semantics.
- Diagnostics: CODE_EXAMPLES `APP-SPEC-ISSUE-001` (filter/format).

### 9.19 Spec Packs - Pure Data Composition

- Mechanism: reusable `SystemSpec` builders that return pure data.
- Reuse: compose specs instead of calling register repeatedly.
- Constraints: deterministic builders; explicit composition order; no implicit scanning.
- ADR links: ADR-006, ADR-013, ADR-020, ADR-025.
- Example: CODE_EXAMPLES `APP-SPEC-PACK-001`.

### 9.20 Spec Composition Order - Base -> Env -> Test

- Mechanism: explicit merge order; later specs override earlier ones.
- Reuse: tiny env/test overlays; deterministic assembly.
- Constraints: order is explicit and documented; no implicit precedence.
- ADR links: ADR-013, ADR-020, ADR-025.
- Example: CODE_EXAMPLES `APP-SPEC-MERGE-001`.

### 9.21 Spec Fingerprint + Injector Cache

- Mechanism: compute a deterministic spec fingerprint; cache compiled injectors by fingerprint.
- Reuse: fast bootstrap across tests/tenants; avoids repeated assembly.
- Constraints: cache store is caller-owned; fingerprint includes stable provider identity and an explicit spec version token; invalidate on spec change.
- ADR links: ADR-013, ADR-020.
- Example: CODE_EXAMPLES `APP-SPEC-HASH-001`.
