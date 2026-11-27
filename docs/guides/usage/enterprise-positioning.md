---
subject: di-effect:guides:usage:enterprise-positioning
role: explanation
state: active
relations:
  part_of: README.md
---

# Enterprise Positioning

This page explains how the core is meant to be used in a large code base: which type to reach for,
where an extension attaches, and which patterns keep the assembly code of an application small.
[DR-0002](../../decisions/dr-0002-effect-five-layer.md) rules the layers and assumes several teams
and long-lived deployments; [DR-0020](../../decisions/dr-0020-enterprise-architecture.md) rules the
package layout around the core.

## Two Views Of One System

### User View

| Level         | Role        | Responsibility                                                       |
| ------------- | ----------- | -------------------------------------------------------------------- |
| `Effect`      | Composition | A function from a context to a `Result`, combined without running it |
| `Computation` | Wrapper     | A function together with the map of its dependencies                 |
| `Injector`    | Execution   | Resolves the dependencies and runs the computation                   |

### Design View

| Layer | Responsibility        | Core components                          |
| ----- | --------------------- | ---------------------------------------- |
| 0     | Type foundation       | `Result[E, T]`                           |
| 1     | Effect composition    | `Effect[R, E, T]`                        |
| 2     | Policy wrapper        | `Computation[R, E, T]`                   |
| 3     | Dependency management | `Registry`, registration, `ScopeManager` |
| 4     | Runtime execution     | `Injector`                               |

`map`, `flat_map`, `alt` and `zip` are methods of `Effect`; they are not layers of their own.
[Architecture Layers](../../architecture/architecture-layers.md) maps the layers to modules.

## Computation As The Extension Point

`Effect` depends on `Result` only, and `Computation` has no method that executes it. Data that
describes a computation therefore attaches to `Computation`, and `Effect` stays a pure composition.

`Computation` has three fields for such data: `metadata`, `policies` and `hooks`. `Computation.map`
keeps them. Neither the injector nor the async injector reads them today: a run uses the dependency
map `dep` and the effect, so a policy or a hook placed on a computation has no effect at run time.

## Terms

- `dep`: the dependency map of a `Computation`, from parameter name to target.
- `ctx`: the context an `Effect` runs with. For a computation it is a dictionary from parameter name
  to value.
- Resolved dependencies: the values the injector resolved for `dep`. They become `ctx`.

## Error Boundaries

- A framework error, such as a missing registration, a cycle or a broken contract, is an exception
  derived from `di_effect_core.exceptions.base.Error`.
- An argument the API refuses, such as a raw string used as a key or a second registration of a key
  without `override=True`, raises the built-in `TypeError` or `ValueError`.
- A business failure is a `Result` failure and composes as a value.

[DR-0028](../../decisions/dr-0028-error-channel-policy.md) rules the two channels.

## Adoption Pattern

- Functional core: `Effect` and `Result` hold the logic and are tested without an injector.
- Wrapper: `Computation` names the dependencies of a function.
- Imperative shell: the injector resolves the dependencies, runs the computation and returns its
  `Result`.

## Application-Layer Minimization Patterns

The patterns reduce the assembly code of an application without a new runtime layer. Three rules
hold for all of them: nothing is registered by a scan or on import, a business error is a `Result`
and a framework error an exception, and an optional dependency is imported on first use
([DR-0025](../../decisions/dr-0025-optional-dependencies.md)).

- **Registry module packs.** One function per area holds the explicit `register` calls. Nothing
  registers on import, the order is fixed by the caller, and nothing is discovered. Records:
  [DR-0006](../../decisions/dr-0006-constructor-injection.md),
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md),
  [DR-0031](../../decisions/dr-0031-field-capability-absorption.md). Example:
  [Application Patterns](application-patterns.md).
- **Typed config adapter.** An adapter parses configuration into a typed object, and services inject
  that object instead of raw environment values. Records:
  [DR-0021](../../decisions/dr-0021-config-dsl-syntax-sugar.md),
  [DR-0025](../../decisions/dr-0025-optional-dependencies.md). Example:
  [Application Patterns](application-patterns.md).
- **DepKey alias map.** An alias between a type key and a name key is declared with
  `Injector.alias`; no key converts into another implicitly. Records:
  [DR-0030](../../decisions/dr-0030-dependency-key-policy.md),
  [DR-0031](../../decisions/dr-0031-field-capability-absorption.md). Example:
  [Application Patterns](application-patterns.md).
- **Provider lifecycle.** The injector calls `__post_init__` after it creates an instance and
  `__pre_destroy__` on singletons at shutdown. Records:
  [DR-0005](../../decisions/dr-0005-scope-abstraction.md),
  [DR-0006](../../decisions/dr-0006-constructor-injection.md). Example:
  [Application Patterns](application-patterns.md).
- **Result pipelines.** Business flow chains `map`, `flat_map` and `map_error` on a `Result`, and
  the `ensure` function, instead of nested exception handlers. Framework errors stay exceptions.
  Records: [DR-0023](../../decisions/dr-0023-result-type-definition.md),
  [DR-0028](../../decisions/dr-0028-error-channel-policy.md). Example:
  [Application Patterns](application-patterns.md).
- **Data-only hooks.** The core emits events and returns data; a plugin formats or exports them.
  Records: [DR-0011](../../decisions/dr-0011-observability-strategy.md),
  [DR-0027](../../decisions/dr-0027-hook-contracts.md). Example:
  [Application Patterns](application-patterns.md).
- **Registry overlays.** Base registrations come first, and an environment or a test replaces some
  with `override=True`. Records: [DR-0005](../../decisions/dr-0005-scope-abstraction.md),
  [DR-0013](../../decisions/dr-0013-progressive-compilation.md). Example:
  [Application Patterns](application-patterns.md).
- **Compiled plans and the global cache.** The injector reuses a compiled plan while the registry
  and graph versions it was compiled under still hold. The global cache is off unless
  `DIConfig(use_global_cache=True)`, and `HybridCache` lives in `di-effect-adapters`. Records:
  [DR-0013](../../decisions/dr-0013-progressive-compilation.md),
  [DR-0016](../../decisions/dr-0016-global-cache.md). Example:
  [Lifecycle and Diagnostics](../../architecture/lifecycle-and-diagnostics.md).
- **Extension adapters.** An adapter for an external system lives outside the core and imports its
  optional dependency on first use. Records:
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md),
  [DR-0025](../../decisions/dr-0025-optional-dependencies.md),
  [DR-0035](../../decisions/dr-0035-orchestration-adapter-contract.md). Example:
  [Application Patterns](application-patterns.md).
- **DI decorators.** `di.use(injector)` returns a facade bound to that injector; its `register` also
  works as a class decorator. `di.injectable` wraps a function that returns a `Result` as a
  `Computation`, and `di.pure` wraps a plain function. Registration stays explicit. Records:
  [DR-0006](../../decisions/dr-0006-constructor-injection.md). Example:
  [Migration Guide](migration-guide.md).
- **Test harness packs.** A shared helper builds a fresh injector for each test from the base pack
  and the test's overrides. Records: [DR-0013](../../decisions/dr-0013-progressive-compilation.md),
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md). Example:
  [Application Patterns](application-patterns.md).
- **Pipeline DSL.** `PipelineSpec` and `StepSpec` of `di-effect-data` describe a pipeline as data.
  Records: [DR-0034](../../decisions/dr-0034-pipeline-dsl-specification.md),
  [DR-0035](../../decisions/dr-0035-orchestration-adapter-contract.md). Example:
  [Data Platform Guide](../data-platform/README.md).
- **Package capability reuse.** Use an existing library for retry, caching, logging and metrics. An
  optional one is declared as an extra of the package that uses it. Records:
  [DR-0008](../../decisions/dr-0008-backports-integration.md),
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md),
  [DR-0025](../../decisions/dr-0025-optional-dependencies.md). Example:
  [Application Patterns](application-patterns.md).
- **Provider manifest.** Providers are declared as data and registered in one loop, in the declared
  order. Records: [DR-0006](../../decisions/dr-0006-constructor-injection.md),
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md),
  [DR-0025](../../decisions/dr-0025-optional-dependencies.md). Example:
  [Application Patterns](application-patterns.md).
- **Hook packs.** The handlers of one concern sit in one plugin object, registered once. Records:
  [DR-0011](../../decisions/dr-0011-observability-strategy.md),
  [DR-0015](../../decisions/dr-0015-opentelemetry.md),
  [DR-0025](../../decisions/dr-0025-optional-dependencies.md),
  [DR-0027](../../decisions/dr-0027-hook-contracts.md). Example:
  [Application Patterns](application-patterns.md).
- **Bootstrap blueprint.** One assembly function builds the injector from the configuration, the
  manifest and the hook plugins. It is application code, not a facade of the core. Records:
  [DR-0006](../../decisions/dr-0006-constructor-injection.md),
  [DR-0013](../../decisions/dr-0013-progressive-compilation.md),
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md),
  [DR-0025](../../decisions/dr-0025-optional-dependencies.md). Example:
  [Application Patterns](application-patterns.md).
- **Declarative SystemSpec.** The whole assembly is immutable data, merged explicitly and turned
  into an injector by one function. Records:
  [DR-0006](../../decisions/dr-0006-constructor-injection.md),
  [DR-0013](../../decisions/dr-0013-progressive-compilation.md),
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md),
  [DR-0025](../../decisions/dr-0025-optional-dependencies.md),
  [DR-0027](../../decisions/dr-0027-hook-contracts.md). Example:
  [SystemSpec and Pipeline Patterns](application-patterns/system-spec-and-pipeline-patterns.md).
- **Spec validation.** A specification is checked before the injector is built: duplicates,
  overrides without a base, missing required keys, providers that are not callable, invalid scopes
  and an empty version. The checks return data. Records:
  [DR-0007](../../decisions/dr-0007-exceptions-implementation.md),
  [DR-0013](../../decisions/dr-0013-progressive-compilation.md),
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md),
  [DR-0028](../../decisions/dr-0028-error-channel-policy.md). Example:
  [SystemSpec and Pipeline Patterns](application-patterns/system-spec-and-pipeline-patterns.md).
- **Spec packs.** A function returns a specification; specifications are composed instead of calling
  `register` repeatedly. Records: [DR-0006](../../decisions/dr-0006-constructor-injection.md),
  [DR-0013](../../decisions/dr-0013-progressive-compilation.md),
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md),
  [DR-0025](../../decisions/dr-0025-optional-dependencies.md). Example:
  [SystemSpec and Pipeline Patterns](application-patterns/system-spec-and-pipeline-patterns.md).
- **Spec composition order.** Specifications merge in an explicit order, base, then environment,
  then test, and a later entry replaces an earlier one. Records:
  [DR-0013](../../decisions/dr-0013-progressive-compilation.md),
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md),
  [DR-0025](../../decisions/dr-0025-optional-dependencies.md). Example:
  [SystemSpec and Pipeline Patterns](application-patterns/system-spec-and-pipeline-patterns.md).
- **Spec fingerprint and injector cache.** A fingerprint of the specification keys a cache of built
  injectors. The caller owns the cache, and a changed specification gives a new fingerprint.
  Records: [DR-0013](../../decisions/dr-0013-progressive-compilation.md),
  [DR-0020](../../decisions/dr-0020-enterprise-architecture.md). Example:
  [SystemSpec and Pipeline Patterns](application-patterns/system-spec-and-pipeline-patterns.md).
