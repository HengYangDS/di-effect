---
Status: stable
Date: 2026-05-14
subject: di-effect:architecture:architecture-layers
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Architecture Layers

This page maps the five layers of the core package to its modules, follows one run through them, and
gives the dependency direction between the packages.
[DR-0002](../decisions/dr-0002-effect-five-layer.md) rules the five layers, and
[DR-0040][decision-package-topology] and
[DR-0041](../decisions/dr-0041-mece-package-ontology-and-extension-modes.md) the package split.

## Layer Model

The layers are responsibilities, not subpackages. All paths are under
`packages/di-effect-core/src/di_effect_core`.

| Layer | Responsibility        | Modules                                                                                                                                                                                                                                                                                                                                                                   |
| ----- | --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0     | Type foundation       | [`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py), [`result/outcomes.py`](../../packages/di-effect-core/src/di_effect_core/result/outcomes.py)                                                                                                                                                                                          |
| 1     | Effect composition    | [`runtime/effect.py`](../../packages/di-effect-core/src/di_effect_core/runtime/effect.py)                                                                                                                                                                                                                                                                                 |
| 2     | Policy wrapper        | [`computation/core.py`](../../packages/di-effect-core/src/di_effect_core/computation/core.py)                                                                                                                                                                                                                                                                             |
| 3     | Dependency management | [`registry/core.py`](../../packages/di-effect-core/src/di_effect_core/registry/core.py), [`registry/registration.py`](../../packages/di-effect-core/src/di_effect_core/registry/registration.py), [`scope/manager.py`](../../packages/di-effect-core/src/di_effect_core/scope/manager.py)                                                                                 |
| 4     | Runtime execution     | [`injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py) with its services [`executor.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/sync/executor.py) and [`resolver.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/sync/resolver.py) under `injector/services/sync/` |

`runtime/effect.py` imports only `result/base.py`, and `computation/core.py` imports no module of
`injector`, `registry` or `scope`: the composition layers do not depend on the runtime layers.

The record numbers no layer for the modules that several layers use: the dependency keys in
[`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py), the dependency
graph in [`graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py), the plan
compiler in [`compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py),
the hook manager in
[`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py) and the map helper
in
[`runtime/maps/backend.py`](../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py).

## Data Flow

| Step                 | Input                                          | Modules                                                     | Output                                                             |
| -------------------- | ---------------------------------------------- | ----------------------------------------------------------- | ------------------------------------------------------------------ |
| Declare dependencies | Types, names, markers and callable signatures  | `keys`, `markers`, `computation`                            | The dependency map of a computation                                |
| Register factories   | A key, a factory, a scope, aliases             | `registry`, `injector/services/sync/registration.py`        | A new registry version, and graph edges inferred from the factory  |
| Build execution plan | A computation, the registry and graph versions | `compiler/core.py`, `injector/plan_ops/compile.py`          | An `ExecutionPlan` with the versions it was compiled under         |
| Resolve dependencies | The plan's dependencies and the overrides      | `injector/resolve_ops`, `scope`, `runtime/lazy.py`          | The context dictionary of the computation                          |
| Execute computation  | The context and the effect                     | `injector/plan_ops/execute.py`, `runtime/effect.py`         | A `Result`                                                         |
| Emit diagnostics     | Events, errors, plan-cache state               | `hooks`, `events`, `diagnostics`, `di-effect-observability` | Event envelopes for the hook plugins, and the diagnostics snapshot |

[Lifecycle and Diagnostics](lifecycle-and-diagnostics.md) gives the owner of each step.

## Dependency Direction

[`.config/checks/import-linter/import-linter.toml`](../../.config/checks/import-linter/import-linter.toml)
is the contract, and the Nox session `imports` checks it. From top to bottom:

1. `di_effect_cli` and `di_effect_orchestration`
1. `di_effect_data`
1. `di_effect_adapters`, `di_effect_governance`, `di_effect_observability` and `di_effect_test`
1. `di_effect_stdlib`
1. `di_effect_core`

A package imports only from the layers below it, so the core imports no other di-effect package.
A package with optional provider dependencies declares them as extras in its own `pyproject.toml`.

## Concurrency Posture

| Variant                                                                                                 | Use when                                             | Boundary                                                               |
| ------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- | ---------------------------------------------------------------------- |
| [`Injector`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)                | Single-threaded synchronous resolution and execution | Its scope takes no lock; it has no coroutine method                    |
| [`ThreadSafeInjector`](../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py) | Synchronous resolution from several threads          | Its scope writes take a reentrant lock; it has no coroutine method     |
| [`AsyncInjector`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py)        | Resolution and execution on an asyncio event loop    | `resolve`, `resolve_all` and `run` are coroutines; registration is not |

[DR-0012](../decisions/dr-0012-thread-safety.md) rules the thread-safe variant and
[DR-0010](../decisions/dr-0010-async-processing.md) the async one.

[decision-package-topology]: ../decisions/dr-0040-package-topology-and-canonical-host-convergence.md
