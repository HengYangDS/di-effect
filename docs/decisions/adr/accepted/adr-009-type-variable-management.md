---
id: ADR-009-type-variable-management
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 3.6
decision_changed: 2026-02-28
record_reviewed: 2026-05-13
summary: Type Variable Management
supersedes:
superseded_by:
links:
---

# ADR-009: Type Variable Management

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 3.6
- **Decision Change Date**: 2026-02-28
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core / type system
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR governs di-effect-core core TypeVar definitions and naming rules;
> user code and plugins are out of scope.
>
> **Ops Note**: No dual-path dependencies; enforcement is via review and type-checking policy;
> runtime backport wrappers are retired.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Start from first-principles invariants; do not treat existing code as authority.

---

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Selection Guidance](#selection-guidance)
- [Architecture Boundary](#architecture-boundary)

**Continued**:

- [Impact Assessment](#impact-assessment)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

di-effect-core relies on algebraic types and effect composition to keep error handling and
computation paths predictable over long time horizons. Type variables are the abstraction that makes
these types composable and mechanically checkable.

Historical, distributed TypeVar definitions introduced semantic drift, variance mismatches, and
inference failures. In an enterprise setting, that translates to slower review cycles, fragile
integrations, and ambiguous type intent. A single, principled governance model is required.

---

## Problem Statement

**Core Question**: How do we govern TypeVar definitions so that core APIs remain variance-correct,
composable, and stable across modules under Python 3.12-3.14?

### First-Principles Requirements - Invariants

- **Semantic invariant**: The same conceptual parameter must map to the same TypeVar binding across
  all core modules (parametricity and representation independence).
- **Behavioral invariant**: Public core signatures must be variance-correct and composable without
  manual remapping or casting.

### Functional Requirements

- **Authority registry**: Core TypeVars are defined once in the registry; core modules import them
  directly (no local redefinitions or renamed forwarding aliases).
- **Single import path**: Core and user code import TypeVars from
  [`di_effect_core.types`][implementation-types-implementation]; the package root does not provide
  forwarding aliases for them.
- **Naming discipline**: Public APIs use T/U/V (values) and E/F (errors); A/B are reserved for
  theory only.
- **Variance discipline**: TypeVars that appear in both positive and negative positions remain
  invariant.
- **Contravariant inputs**: Use \*\_contra only for callback inputs, never for public data
  structures.
- **Promotion rule**: Local TypeVars used across 3+ core modules are promoted to the registry (Rule
  of Three).
- **Local-only allowance**: Module-local TypeVars are permitted if they do not shadow registry
  names.

**Continued**:

- **Decorator signatures**: Use `ParamSpec`/`Concatenate` from Python 3.12 stdlib `typing`;
  `ParamSpec` is local-only and not part of the core registry.

### Assumptions

- **Type checking**: Static type checkers are part of the core development workflow.
- **Generic APIs**: Core APIs expose generic signatures to users and extensions.

### Non-Goals

- **Third-party enforcement**: This ADR does not constrain external libraries or user code.
- **Automatic refactors**: This ADR does not mandate automated rewrites of prior code.
- **Runtime typing**: This ADR does not require runtime TypeVar validation.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Follow
  [Guidelines: Context + Rationale (Docs Mirror)][policy-context-rationale-type-system]; no PEP 695
  syntax; use classic TypeVar.
- **Dependency Policy**: Prefer Python 3.12 stdlib `typing`; avoid extra typing libraries in core.
- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../../pyproject.toml);
  avoid bespoke frameworks.
- **Dependency Versions**: Version ranges are owned by [pyproject.toml](../../../../pyproject.toml)
  and lock files; older versions may be pinned while newer versions use compatible ranges.
- **Authority**: Python compatibility is defined in
  [Python portability authority][config-python-portability-authority-config]; dependency versions
  are defined in [pyproject.toml](../../../../pyproject.toml) and lock files;
  [tox.ini](../../../../tox.ini) is a matrix projection.

---

## Decision

**Selected Approach**: A core TypeVar registry authority plus strict naming and variance rules, with
local-only TypeVars governed by Rule of Three.

### Key Properties Coverage

| Invariant                       | How the design guarantees it                                               |
| ------------------------------- | -------------------------------------------------------------------------- |
| Parametricity across modules    | Single registry for core TypeVars                                          |
| Variance soundness              | Invariance for mixed positions; explicit contravariance only for callbacks |
| Composability without remapping | Naming and promotion rules prevent binding drift                           |

### Key Object Mapping - Authority

| Component           | Data Structure                                                                                                                 | Rationale                                                  |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------- |
| TypeVar Registry    | Module [`di_effect_core.types`](../../../../packages/di-effect-core/src/di_effect_core/types.py) (R, E, T, E_contra, T_contra) | Single binding for core semantics                          |
| Local Mapping Names | Local names (U, V, F)                                                                                                          | Clear intent in combinators without polluting the registry |
| Read-only Views     | Local covariant Protocols                                                                                                      | Safe covariance without changing core invariance           |

**Notes**: A/B are reserved for theoretical laws and must not appear in public API signatures.
Read-only covariant Protocols are allowed only as local views and must not shadow registry names.
The registry module is the only authority for core TypeVars.

---

## Rationale

### Distributed TypeVars

- **Strengths**: Local freedom, minimal upfront governance.
- **Constraints**: Semantic drift, variance mismatches, and broken cross-module composition.

### Global Covariance by Default

- **Strengths**: Simpler mental model for success types.
- **Constraints**: Unsound when TypeVars appear in both positive and negative positions.

### PEP 695 Syntax

- **Strengths**: Cleaner syntax.
- **Constraints**: Not available in Python 3.12-3.14 support window.

### TypeVar Registry - Selected

- **Strengths**: Single binding, predictable inference, stable review semantics.
- **Constraints**: Requires discipline and periodic governance.

---

## Selection Guidance

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Type parameter]) --> Shared{Used in 3+ mods?}
 Shared -->|Yes| Registry[Add to Registry]
 Shared -->|No| Local[Local TypeVar]
 Local --> Mixed{Mixed variance?}
 Mixed -->|Yes| Invariant[Invariant TypeVar]
 Mixed -->|No| Variance[Use _contra/_co]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Invariant,Local,Registry,Variance step
 class Mixed,Shared decision
 class Start terminal
```

### Derivation Steps - From Invariants to Design

1. Parametricity across modules -> single TypeVar Registry.
1. Mixed variance positions -> invariant core TypeVars.
1. Composability requirement -> ban A/B in API; adopt T/U/V and E/F naming.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 R1["TypeVar Registry"]:::core
 R2["Naming+Variance"]:::core
 R1 --- R2
 end
 subgraph Extension["Extension"]
 direction TB
 E1["Local TypeVars"]:::boundary
 E2["RO Protocol Views"]:::boundary
 E1 --- E2
 end
 subgraph User["User Layer"]
 direction TB
 U1["Business Generics"]:::user
 U2["External Libraries"]:::user
 U1 --- U2
 end
 Core --> Extension --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
 style Core fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 style Extension fill:#f5f3ff,stroke:#e9d5ff,stroke-width:1px,color:#0f172a
 style User fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
```

**Isolation Mechanism**: Core registry and rules are authoritative; extensions may define local
TypeVars but cannot shadow core names.

---

## Impact Assessment

### Advantages

- **Stable semantics**: Type meanings are consistent across core modules.
- **Predictable inference**: Type checkers see a single binding per concept.
- **Lower review cost**: Naming conventions encode intent and reduce ambiguity.

### Risks and Mitigations

| Risk                 | Impact                      | Level  | Mitigation                                   |
| -------------------- | --------------------------- | ------ | -------------------------------------------- |
| Migration friction   | Inconsistent existing usage | Medium | Phase-in policy and review checklist         |
| Over-centralization  | Slower local iteration      | Low    | Rule of Three for promotion                  |
| Misuse of covariance | Unsound signatures          | Medium | Covariance only in local read-only Protocols |

---

## Alternatives

| Option               | Assessment                            | Conclusion  |
| -------------------- | ------------------------------------- | ----------- |
| Distributed TypeVars | High drift and low composability      | Not adopted |
| Default covariance   | Unsound for mixed positions           | Not adopted |
| PEP 695 syntax       | Not supported in compatibility window | Not adopted |

---

## References

- **[ADR-008](adr-008-backports-integration.md)**: Retired runtime-backport boundary
- **[ADR-023](adr-023-result-type-definition.md)**: Result type definition depends on this TypeVar
  policy
- PEP 483: The Theory of Type Hints
- PEP 484: Type Hints
- Python `typing` documentation

---

## Appendix

### Design Prototypes - Representative Examples

#### Registry module - prototype

```python
# di_effect_core/types.py
from typing import TypeVar

R = TypeVar("R")
E = TypeVar("E", bound=Exception)
T = TypeVar("T")

E_contra = TypeVar("E_contra", bound=Exception, contravariant=True)
T_contra = TypeVar("T_contra", contravariant=True)

__all__ = [
    "R",
    "E",
    "T",
    "E_contra",
    "T_contra",
]
```

#### Local mapping usage - prototype

```python
from typing import Callable, TypeVar

from di_effect_core.result.base import Result
from di_effect_core.types import E, T

U = TypeVar("U")
F = TypeVar("F", bound=Exception)


def map_result(result: Result[E, T], f: Callable[[T], U]) -> Result[E, U]:
    return result.map(f)
```

### TypeVar Registry - Authority

| Name     | Variance      | Bound     | Meaning                        |
| -------- | ------------- | --------- | ------------------------------ |
| R        | Invariant     | None      | Environment or dependency type |
| E        | Invariant     | Exception | Error type                     |
| T        | Invariant     | None      | Success value type             |
| E_contra | Contravariant | Exception | Error callback input           |
| T_contra | Contravariant | None      | Value callback input           |

### Binding Identity

TypeVar identity is defined by its binding, not its name. Two modules that independently declare E =
TypeVar('E') create different bindings even if the names match. This breaks cross-module composition
and violates the parametricity invariant.

### Variance Reasoning - Textual

If a TypeVar appears in both input (negative) and output (positive) positions within the same public
type, only invariance preserves substitution safety. Covariance is permitted only for read-only
views that never accept the TypeVar as an input.

Python typing does not allow `bound=Exception` with `covariant=True` on the same TypeVar. Core
TypeVars remain invariant in the registry; any covariance is a property of read-only Protocol views,
not the registry definition.

### Naming Conventions - Authority

| Use Case                | Name(s)            | Notes                                                                 |
| ----------------------- | ------------------ | --------------------------------------------------------------------- |
| Environment/dependency  | R                  | Dependency/context only                                               |
| Dependency key          | K, KType, KName    | DepKey and key wrappers ([ADR-030](adr-030-dependency-key-policy.md)) |
| Success value (current) | T                  | Primary value type                                                    |
| Success value (mapped)  | U, V               | Use for map/flat_map results                                          |
| Error (current)         | E                  | Primary error type (bound to Exception in core)                       |
| Error (mapped)          | F                  | Use for map_error or error transforms                                 |
| Contravariant inputs    | T_contra, E_contra | Callback inputs only; `E_contra` bound to Exception                   |
| Read-only views         | T_co, E_co         | Local Protocols only; keep local, no forwarding alias                 |
| Theory-only symbols     | A, B               | Laws/proofs only; never in public API                                 |

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                         | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | ------------------------------------------------------- | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 3.6     | 2026-02-28 | Amended      | Doc maintenance: update Result import paths.            | Changes active ruling while preserving the decision identity.      | [References](#references) + [Decision](#decision)               |
| 3.5     | 2026-01-26 | Clarified    | Clarify R as dependency/context (remove Reader wording) | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Rationale](#rationale)                 |
| 1.0     | 2026-01-21 | Accepted     | Initial policy draft                                    | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[implementation-types-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/types.py
[policy-context-rationale-type-system]: ../../../../rules/guidelines/decision/context-rationale.md#type-system
