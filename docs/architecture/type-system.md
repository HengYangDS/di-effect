---
Status: stable
Date: 2026-05-14
subject: di-effect:architecture:type-system
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Type System

This page summarizes the types of the core package: the type variables, the runtime types, the
dependency keys and the markers. All paths are under `packages/di-effect-core/src/di_effect_core`.

The decision records behind them are [DR-0009](../decisions/dr-0009-type-variable-management.md) for
type variables, [DR-0023](../decisions/dr-0023-result-type-definition.md) for `Result`,
[DR-0022](../decisions/dr-0022-operator-overloading.md) for the operators,
[DR-0030](../decisions/dr-0030-dependency-key-policy.md) for dependency keys,
[DR-0006](../decisions/dr-0006-constructor-injection.md) for injection by annotation,
[DR-0033](../decisions/dr-0033-dependency-cycle-policy.md) for cycles and
[DR-0029](../decisions/dr-0029-mapbackend-strategy.md) for the map backend.

## Core Type Variables

[`types.py`](../../packages/di-effect-core/src/di_effect_core/types.py) declares the shared type
variables:

| Symbol                 | Meaning                                    |
| ---------------------- | ------------------------------------------ |
| `R`                    | The context a computation runs in          |
| `E`                    | The error value type                       |
| `T`                    | The success value type                     |
| `K`, `KType`, `KName`  | Bound to `DepKey`, `TypeKey` and `NameKey` |
| `E_contra`, `T_contra` | Contravariant variants of `E` and `T`      |

`Result`, `Effect` and `Computation` declare their own parameters named `R`, `E` and `T` with the
bracket syntax of Python 3.12. Those parameters are separate objects from the variables of
`types.py`, and `E` carries no bound in either place.

## Runtime Types

| Type                   | Module                                                                                                                                                                              | Contract                                                                                                                                                              |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Result[E, T]`         | [`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py) and [`result/outcomes.py`](../../packages/di-effect-core/src/di_effect_core/result/outcomes.py) | A success or a failure, built with `Result.success` and `Result.failure`; `map`, `flat_map`, `map_error`, `or_else`, `fold`, `unwrap`, and tracing and audit metadata |
| `Effect[R, E, T]`      | [`runtime/effect.py`](../../packages/di-effect-core/src/di_effect_core/runtime/effect.py)                                                                                           | A function from a context `R` to a `Result[E, T]`; `map`, `flat_map`, `alt`, `zip` and `run`, with the operators `<<`, `>>`, `\|` and `@` for the first four          |
| `Computation[R, E, T]` | [`computation/core.py`](../../packages/di-effect-core/src/di_effect_core/computation/core.py)                                                                                       | A function wrapper that holds an `Effect`, the dependency map, metadata, policies and hooks; it has no method that executes it                                        |
| `Lazy[T]`              | [`runtime/lazy.py`](../../packages/di-effect-core/src/di_effect_core/runtime/lazy.py)                                                                                               | A dependency that resolves on first access, through `get()` or, under the async injector, `await lazy.aget()`                                                         |
| `ExecutionPlan`        | [`compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py)                                                                                             | A compiled computation with the registry and graph versions it was compiled under                                                                                     |

Free functions extend `Result`: `ensure`, `zip`, `zip_with`, `apply`, `swap`, `map_or` and
`map_or_else` in
[`result/combinators.py`](../../packages/di-effect-core/src/di_effect_core/result/combinators.py),
and `attempt` and `safe`, which return a raised exception as a failure, by default for eight
built-in exception types, in
[`result/safe.py`](../../packages/di-effect-core/src/di_effect_core/result/safe.py).

## Dependency Identity

| Key       | Module                                                                          | Identity                                                                 |
| --------- | ------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| `TypeKey` | [`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py) | A Python type; its canonical name is the module and the qualified name   |
| `NameKey` | [`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py) | A dotted name, normalized on construction, with an optional display name |
| `DepKey`  | [`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py) | The union of `TypeKey` and `NameKey`                                     |

`Injector.register` and `Injector.resolve` also accept a bare class and treat it as its `TypeKey`.
They refuse a raw string with `TypeError`: a named dependency needs a `NameKey`.
[`keys/normalize.py`](../../packages/di-effect-core/src/di_effect_core/keys/normalize.py) holds the
conversions and
[`keys/identity.py`](../../packages/di-effect-core/src/di_effect_core/keys/identity.py) the string
forms of a key.

## Dependency Markers

A marker in a parameter annotation says how the parameter is filled:

| Marker         | Module                                                                                          | Meaning                                                       |
| -------------- | ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| `Inject[T]`    | [`markers/injection.py`](../../packages/di-effect-core/src/di_effect_core/markers/injection.py) | Resolve `T` from the injector                                 |
| `Param[T]`     | [`markers/injection.py`](../../packages/di-effect-core/src/di_effect_core/markers/injection.py) | An argument passed at call time, not injected                 |
| `Value[T]`     | [`markers/values.py`](../../packages/di-effect-core/src/di_effect_core/markers/values.py)       | Resolve the `NameKey` named after the parameter               |
| `ConfigKey[T]` | [`markers/values.py`](../../packages/di-effect-core/src/di_effect_core/markers/values.py)       | Resolve the `NameKey` named `config.` plus the parameter name |

[`markers/spec.py`](../../packages/di-effect-core/src/di_effect_core/markers/spec.py) parses an
annotation into a `ParamSpec`, and
[`computation/marker_contracts.py`](../../packages/di-effect-core/src/di_effect_core/computation/marker_contracts.py)
builds the dependency map of a computation and the marker coverage report.

## Persistent Maps

[`runtime/maps/backend.py`](../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py)
selects the persistent map implementation. In the default mode `auto` it takes `immutables` when
that package is installed and `pyrsistent` otherwise. Its names are `MapBackend`,
`MapBackendSelection`, `map_backend` and `select_map_backend`.

## Import Example

```python
from di_effect_core.computation.core import Computation
from di_effect_core.keys.core import TypeKey
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E, R, T
```
