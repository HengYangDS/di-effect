---
Status: stable
Date: 2026-04-14
---

# Core Type System Specification and Generic Constraints

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Type System Specification](../type-system.md)
- **Back**: [Type System Specification](../type-system.md)

## Core Type System Specification

- **Document Series**: 02 Type System (Part 1/2)
- **Previous**: [Module Dependencies and Extensions][ref-1]
- **Next**: [Type Constraints and Generics](#type-constraints-and-generics)
- **Reading Time**: 25 minutes

### Section Index

This document is split into focused sections:

- [This Document Covers](#this-document-covers)
- [Target Audience](#target-audience)
- [Prerequisites](#prerequisites)
- [Type Constraints and Generic Rules](#type-constraints-and-generic-rules)
- [Type Variable Registry](#type-variable-registry)
- [Naming Rules Summary](#naming-rules-summary)
- [Variance Selection Decision Tree](#variance-selection-decision-tree)
- [Conservative Strategy](#conservative-strategy)
- [Summary](#summary)
- [Next Steps](#next-steps)

For cross-links and navigation, use the section index above.

---

## Type Constraints and Generics

- **Document Series**: 02 Type System (Part 2/2)
- **Previous**: [Core Type System Specification](#core-type-system-specification)
- **Next**: [Core Type Implementation](../implementation-reference/core-type-implementation.md)
- **Reading Time**: 15 minutes

### This Document Covers

- [Type Constraints and Generic Rules](#type-constraints-and-generic-rules)
- [Summary](#summary)

### Target Audience

Advanced developers who need a deep understanding of type constraints and generic rules.

### Prerequisites

- Read [Core Type System Specification](#core-type-system-specification)
- Understand the Python type system
- Familiar with covariance and contravariance

### Type Constraints and Generic Rules

> **Section Goal**: Define type variable constraints and variance rules.

#### Generic constraints - auto-accepted ADR items

**Type variable definitions**:

| Type var | Constraint  | Usage                              |
| -------- | ----------- | ---------------------------------- |
| `R`      | invariant   | Effect/Computation dependency type |
| `E`      | `Exception` | error type                         |
| `T`      | none        | success value type                 |

```python
"""Generic constraints (auto-accepted ADR items)."""

from di_effect_core.types import R, E, T

## Allowed: Exception subclasses
## Not allowed: str, int, dict, non-exception custom classes
TypeVars = (R, E, T)
```

#### Centralized type variable management

> **Design standard**: This section defines the type variable management standard for
> implementation.

#### Single Source Principle

**Requirement**: All modules must import type variables from the single source; do not redefine
locally. **Allowed usage**:

```python
## All framework modules import from a single source
from typing import Callable, Generic, TypeVar
from di_effect_core.types import R, E, T

## Example (local type vars use U/V)
U = TypeVar("U")


class Effect(Generic[R, E, T]):
    def map(self, f: Callable[[T], U]) -> "Effect[R, E, U]":
        raise NotImplementedError(
            "Implementation lives in di_effect_core.runtime.effect"
        )
```

**Forbidden patterns**:

```python
## Local redefinition (causes type mismatches)
from typing import TypeVar

R = TypeVar("R")

## Changing variance (breaks the type system)
R = TypeVar("R", covariant=True)  # incorrect variance
```

#### Type Variable Registry

**Core type variables** (implemented in
[`packages/di-effect-core/src/di_effect_core/types.py`][ref-2]):

| Name       | Variance      | Constraint  | Usage                              | Doc reference     |
| ---------- | ------------- | ----------- | ---------------------------------- | ----------------- |
| `R`        | invariant     | none        | Effect/Computation dependency type | 02.01 Section 1.2 |
| `E`        | invariant     | `Exception` | Result error type                  | ADR-023           |
| `T`        | invariant     | none        | Result/Effect success type         | 02.01 Section 1.2 |
| `E_contra` | contravariant | `Exception` | error callback input               | 02.02 Section 5.2 |
| `T_contra` | contravariant | none        | value callback input               | 02.02 Section 5.2 |

**Note**: A/B are only used for theory and law explanation; they do not appear in public API or the
registry ([ADR-009](../../adr/accepted/adr-009-type-variable-management.md)).

#### [`types.py`](../../../packages/di-effect-core/src/di_effect_core/types.py) Design Standard

**File location**: [`packages/di-effect-core/src/di_effect_core/types.py`][ref-3]

**Full implementation** (about 30 lines of core code):

```python
"""Global type variable definitions for the framework.

Design principles:
1. Single source: all modules import from here
2. Consistent naming: follow existing conventions (02.02 Section 5.1)
3. Minimal change: do not introduce new abstractions
4. Generality first: core library stays domain-agnostic

Maintenance guide:
- Do not define core type vars outside this file
- New type vars require architecture review
- Updating existing definitions requires updating all references

Notes:
- File name is
  [`types.py`](../../../packages/di-effect-core/src/di_effect_core/types.py) (not `_types.py`), no
  stdlib conflict
- Import via di_effect_core.types everywhere (core and users)
"""

from typing import TypeVar

## ============================================================================
## Core type variables (exactly aligned with 02.01/02.02 documents)
## ============================================================================

__all__ = ["R", "E", "T", "E_contra", "T_contra"]

## ===== Dependency type (Invariant) =====
R = TypeVar("R")
"""Effect/Computation dependency type (invariant).

Why invariant: dependency context is both read and written.
Use cases: Effect[R, E, T], Computation[R, E, T]
Doc reference: 02.01 Section 1.2
"""

## ===== Invariant types =====
E = TypeVar("E", bound=Exception)
"""Error type (bounded, invariant).

Why bounded: restrict errors to Exception subclasses.
Why invariant: Result[E, T] reads and writes error values.
Use case: Result[E, T]
Doc reference: 03.01 Section 3
"""

T = TypeVar("T")
"""Generic type (invariant, unbounded).

Why invariant: injector has bidirectional type flow.
Use case: Injector.resolve(Type[T]) -> T
Doc reference: 02.01 Section 3.2.3
"""

## Note: local TypeVars like U/V/F are not in this registry.

## ===== Contravariant types =====
E_contra = TypeVar("E_contra", bound=Exception, contravariant=True)
"""Error handler parameter type (contravariant).

Why contravariant: only used as function input, not return.
Use case: Callable[[E_contra], None] - error callbacks, log handlers.
Example: def on_error(error: E_contra) -> None
Doc reference: 02.02 Section 5.2
"""

T_contra = TypeVar("T_contra", contravariant=True)
"""Consumer parameter type (contravariant).

Why contravariant: only used as function input, not return.
Use case: Callable[[T_contra], None] - data consumers, event listeners.
Example: def consume(value: T_contra) -> None
Doc reference: 02.02 Section 5.2
"""
```

**Export strategy (SSOT)**: Do not re-export type variables in `__init__.py`. Always import via
`di_effect_core.types` to avoid dual entry points and type drift.

#### Naming Rules Summary

| Suffix    | Meaning       | Example                | Use case                                     |
| --------- | ------------- | ---------------------- | -------------------------------------------- |
| `_co`     | covariant     | `T_co`                 | only return types (not used by default here) |
| `_contra` | contravariant | `E_contra`, `T_contra` | parameter-only types (callbacks)             |
| none      | invariant     | `R`, `E`, `T`          | default for public type params               |

#### Variance Selection Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start["Need generic?"] --> Q1{"Return only?"}
 Q1 -->|Yes| Covariant["Covariant T_co"]
 Q1 -->|No| Q2{"Parameter only?"}
 Q2 -->|Yes| Contravariant["Contravariant E/T"]
 Q2 -->|No| Invariant["Invariant R,E,T"]
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class Start,Q1,Q2 layer1
 class Covariant,Contravariant,Invariant layer2
```

#### Conservative Strategy

**Design principle**: The framework adopts a **conservative variance strategy**.

| Scenario               | Recommended variance | Reason                             | Frequency |
| ---------------------- | -------------------- | ---------------------------------- | --------- |
| Effect dependency type | invariant            | Core public type remains invariant | High      |
| Callback parameter     | contravariant        | Input-only, no return              | Medium    |
| **All other cases**    | **invariant**        | Avoid unexpected type errors       | Default   |

**Rationale**:

- Covariance/contravariance improves flexibility, but should be used only when explicit.
- When unsure, choose invariant as the safest option.
- Most frameworks adopt conservative variance to avoid complexity.

**Contravariant usage examples**:

```python
from typing import Callable
from di_effect_core.types import E_contra, T_contra

## Error handler (accepts errors, returns nothing)
ErrorHandler = Callable[[E_contra], None]

## Data consumer (accepts data, returns nothing)
DataConsumer = Callable[[T_contra], None]

## Event listener (accepts event, returns nothing)
EventListener = Callable[[T_contra], None]
```

#### Implementation Checks

**Automated checks** (configure during implementation):

```bash
## TypeVar import gate (duplicate definitions)
SSOT-13 # TypeVar import gate (see runbook registry)

## mypy strict checking
RUN-90
```

See [Runbook Registry](../../guides/reference/runbook-registry.md#ssot-checks-direct) for `SSOT-13`
and [RUN-90](../../guides/reference/runbook-registry.md#code-quality-local) for mypy strict
checking.

**Checklist**:

- [ ] All modules import type vars from `di_effect_core.types`
- [ ] No local `TypeVar('R')` definitions
- [ ] [`types.py`](../../../packages/di-effect-core/src/di_effect_core/types.py) exists and contains
  all core types
- [ ] Do not re-export type vars in `__init__.py` (use
  [`di_effect_core.types`](../../../packages/di-effect-core/src/di_effect_core/types.py) only)
- [ ] [RUN-90](../../guides/reference/runbook-registry.md#code-quality-local) passes

#### Variance rules - ADR-017 no HKT

**Variance rules**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 A1["Effect[R,E,Cat]"] -->|invariant| A2["Effect[R,E,An]"]
 B1["Comp[R,E,Cat]"] -->|invariant| B2["Comp[R,E,An]"]
 C1["resolve(Cat)"] -->|invariant| C2["resolve(Animal)"]
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class A1,A2 layer1
 class B1,B2 layer1
 class C1,C2 layer2
```

**Rule summary**:

| Type                   | Variance  | Rule                                               |
| ---------------------- | --------- | -------------------------------------------------- |
| `Effect[R, E, T]`      | invariant | Effect[Cat] != Effect[Animal]                      |
| `Computation[R, E, T]` | invariant | Computation[Cat] != Computation[Animal]            |
| `Injector`             | invariant | Type[T] invariant, resolve(Cat) != resolve(Animal) |

### Summary

> **Section Goal**: Summarize the type system and ADR application.

**Five-layer architecture**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 L0["Layer 0: Result"] --> L1["Layer 1: Effect"]
 L1 --> L2["Layer 2: Comp"]
 L2 --> L3["Layer 3: Reg/Scope"]
 L3 --> L4["Layer 4: Injector"]
 L4 -. variant .-> T["ThreadSafeInjector"]
 L4 -. variant .-> A["AsyncInjector"]
 classDef layer0 fill:#f8fafc,stroke:#94a3b8,stroke-width:2px,color:#0f172a
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class L0 layer0
 class L1 layer1
 class L2,L3 layer2
 class L4,T,A layer3
```

**Core features**:

| Feature                 | Implementation                                     | ADR                       |
| ----------------------- | -------------------------------------------------- | ------------------------- |
| Five-layer architecture | Result/Effect/Computation/Registry/Scope/Injector  | ADR-002                   |
| Immutability            | di_effect_compat.runtime.attrs.frozen + pyrsistent | ADR-001                   |
| Error handling          | run() returns Result, Error-based exceptions       | ADR-004, ADR-007          |
| Concurrency support     | single-threaded/multi-threaded/async               | ADR-012, ADR-010          |
| Performance             | compilation + cache + backports                    | ADR-013, ADR-016, ADR-008 |

**Type system**:

- **Core types**: Effect[R, E, T], Computation[R, E, T], Injector
- **Supporting types**: Scope, Registration, DependencyGraph, DIConfig
- **Generic constraints**: R (invariant), E (Exception)
- **Variance rules**: Effect/Computation invariant, Injector invariant

### Next Steps

Read [Core Type Implementation](../implementation-reference/core-type-implementation.md) for
implementation details.

- **Copyright**: (c) 2026 di-effect Project
- **License**: Apache 2.0
- **Maintenance**: Active Development

[ref-1]: ../architecture-layers/module-dependencies-and-extensions.md
[ref-2]: ../../../packages/di-effect-core/src/di_effect_core/types.py
[ref-3]: ../../../packages/di-effect-core/src/di_effect_core/types.py
