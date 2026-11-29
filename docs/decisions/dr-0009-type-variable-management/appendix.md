---
subject: di-effect:decision:dr-0009:appendix
role: explanation
state: canonical
relations:
  part_of: ../dr-0009-type-variable-management.md
---

# DR-0009 Appendix

This page holds the selection diagram, the boundary diagram and the reference tables of
[DR-0009](../dr-0009-type-variable-management.md). They illustrate the decision and add nothing to
it. The code owned the declarations in `types.py`; 0.5.0 removes it, and each generic
declares its own type parameters.

## Selection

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

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

## Type variable registry

| Name     | Variance      | Bound   | Meaning                        |
| -------- | ------------- | ------- | ------------------------------ |
| R        | Invariant     | None    | Environment or dependency type |
| E        | Invariant     | None    | Error type                     |
| T        | Invariant     | None    | Success value type             |
| K        | Invariant     | DepKey  | Any dependency key             |
| KType    | Invariant     | TypeKey | Type-based dependency key      |
| KName    | Invariant     | NameKey | Name-based dependency key      |
| E_contra | Contravariant | None    | Error callback input           |
| T_contra | Contravariant | None    | Value callback input           |

## Naming conventions

| Use case                  | Names              | Notes                                                                    |
| ------------------------- | ------------------ | ------------------------------------------------------------------------ |
| Environment or dependency | R                  | Dependency or context only                                               |
| Dependency key            | K, KType, KName    | DepKey and its wrappers ([DR-0030](../dr-0030-dependency-key-policy.md)) |
| Success value, current    | T                  | Primary value type                                                       |
| Success value, mapped     | U, V               | Results of map and flat_map                                              |
| Error, current            | E                  | Primary error type                                                       |
| Error, mapped             | F                  | Results of map_error or an error transform                               |
| Contravariant inputs      | T_contra, E_contra | Callback inputs only                                                     |
| Read-only views           | T_co, E_co         | Local protocols only, never a forwarding alias                           |
| Theory-only symbols       | A, B               | Laws and proofs only, never in a public API                              |

## Variance reasoning

If a type variable appears in both an input (negative) and an output (positive) position within one
public type, only invariance preserves substitution safety. Covariance is permitted only for a
read-only view that never accepts the type variable as an input.

Binding identity is what counts. Two modules that each declare a type variable called E create
different bindings even though the names match, which breaks cross-module composition and violates
the parametricity invariant.
