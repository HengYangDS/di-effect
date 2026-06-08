---
Status: stable
Date: 2026-05-14
---

# Type System

- **Last Updated**: 2026-05-14
- **Status**: Active
- **Reference map**: [Architecture](README.md)

This document summarizes the current type contracts. The implementation truth is the source under
`packages/di-effect-core/src/di_effect_core`.

## Authority Trace

This type summary is derived from
[ADR-009](../decisions/adr/accepted/adr-009-type-variable-management.md),
[ADR-023](../decisions/adr/accepted/adr-023-result-type-definition.md),
[ADR-029](../decisions/adr/accepted/adr-029-mapbackend-strategy.md),
[ADR-030](../decisions/adr/accepted/adr-030-dependency-key-policy.md),
[ADR-032](../decisions/adr/accepted/adr-032-python-portability-boundary.md),
[ADR-033](../decisions/adr/accepted/adr-033-dependency-cycle-policy.md), the core source modules
linked below, and the Python portability policy.

## Core Type Variables

[`di_effect_core/types.py`](../../packages/di-effect-core/src/di_effect_core/types.py) is the shared
type-variable owner:

| Symbol                | Meaning                             | Primary users                                |
| --------------------- | ----------------------------------- | -------------------------------------------- |
| `R`                   | Runtime environment or context type | `Effect[R, E, T]`, `Computation[R, E, T]`    |
| `E`                   | Error value type                    | `Result[E, T]`, `Effect[R, E, T]`            |
| `T`                   | Success value type                  | `Result[E, T]`, `Effect[R, E, T]`, `Lazy[T]` |
| `K`, `KType`, `KName` | Dependency-key-bound variables      | Key helpers and registry code                |

Do not redeclare these symbols in architecture examples. Import them from the canonical module when
code needs them.

## Runtime Types

| Type                   | Module                                                                                                                                                                              | Contract                                                                                                                   |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `Result[E, T]`         | [`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py) and [`result/outcomes.py`](../../packages/di-effect-core/src/di_effect_core/result/outcomes.py) | Abstract success/failure channel with `Success` and `Failure` variants, metadata, mapping, folding, and unwrapping helpers |
| `Effect[R, E, T]`      | [`runtime/effect.py`](../../packages/di-effect-core/src/di_effect_core/runtime/effect.py)                                                                                           | Pure Reader + Result composition with map, flat-map, fallback, zip, and operator aliases                                   |
| `Computation[R, E, T]` | [`computation/core.py`](../../packages/di-effect-core/src/di_effect_core/computation/core.py)                                                                                       | Callable wrapper that carries dependency metadata, marker validation, policies, hooks, and an `Effect`                     |
| `Lazy[T]`              | [`runtime/lazy.py`](../../packages/di-effect-core/src/di_effect_core/runtime/lazy.py)                                                                                               | Deferred dependency resolution helper used for lazy edges and cycle-safe access                                            |
| `ExecutionPlan`        | [`compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py)                                                                                             | Compiled computation plan with dependency snapshots and compatibility reporting                                            |

## Dependency Identity

Dependency keys are explicit value objects:

| Key       | Module                                                                          | Identity                                             |
| --------- | ------------------------------------------------------------------------------- | ---------------------------------------------------- |
| `TypeKey` | [`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py) | Canonical module and qualified name of a Python type |
| `NameKey` | [`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py) | Normalized name string with optional display label   |
| `DepKey`  | [`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py) | Union of `TypeKey` and `NameKey`                     |

Normalization helpers live in [`keys/normalize.py`][implementation-normalize-implementation].
Identity helpers live in
[`keys/identity.py`](../../packages/di-effect-core/src/di_effect_core/keys/identity.py).

## Dependency Markers

Markers keep callable parameters explicit:

| Marker         | Module                                                                                          | Meaning                                                      |
| -------------- | ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| `Inject[T]`    | [`markers/injection.py`](../../packages/di-effect-core/src/di_effect_core/markers/injection.py) | Resolve `T` from dependency injection                        |
| `Param[T]`     | [`markers/injection.py`](../../packages/di-effect-core/src/di_effect_core/markers/injection.py) | Treat `T` as a runtime parameter, not an injected dependency |
| `Value[T]`     | [`markers/values.py`](../../packages/di-effect-core/src/di_effect_core/markers/values.py)       | Resolve a named value dependency                             |
| `ConfigKey[T]` | [`markers/values.py`](../../packages/di-effect-core/src/di_effect_core/markers/values.py)       | Resolve a named configuration dependency                     |

[`markers/spec.py`](../../packages/di-effect-core/src/di_effect_core/markers/spec.py) parses marker
annotations into `ParamSpec`.
[`computation/marker_contracts.py`][implementation-marker-contracts-implementation] owns marker
inference, strictness, diagnostics, and validation messages.

## Persistent Maps

Persistent map selection belongs to
[`di_effect_core.runtime.maps.backend`][implementation-backend-implementation]. Use `MapBackend`,
`MapBackendSelection`, `map_backend`, and `select_map_backend` under their canonical names. Removed
persistent-map aliases are not valid architecture vocabulary.

## Import Discipline

Use explicit submodule imports:

```python
from di_effect_core.computation.core import Computation
from di_effect_core.keys.core import TypeKey
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E, R, T
```

Do not import from package roots and do not document package-root facades.

[implementation-backend-implementation]: ../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
[implementation-marker-contracts-implementation]: ../../packages/di-effect-core/src/di_effect_core/computation/marker_contracts.py
[implementation-normalize-implementation]: ../../packages/di-effect-core/src/di_effect_core/keys/normalize.py
