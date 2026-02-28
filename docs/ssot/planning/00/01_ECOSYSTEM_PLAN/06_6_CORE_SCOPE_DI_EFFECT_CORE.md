# 6. Core Scope (di-effect-core)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_ECOSYSTEM_PLAN.md](../01_ECOSYSTEM_PLAN.md)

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
