# Monad Decision Guide

- **Version**: 0.1
- **Last Updated**: 2026-03-01
- **Scope**: di-effect-core / di-effect-fp / monad selection
- **Audience**: architects, library designers, advanced users
- **Status**: Active
- **Reference map**: [FP Guides Index](README.md)

> **Section Goal**: Decide when IO/State/Reader/Writer monads are necessary beyond core
> Result/Effect, and where they live.

## Decision Summary

| Need                     | Use               | Location         | Notes                      |
| ------------------------ | ----------------- | ---------------- | -------------------------- |
| Error/value channel      | `Result[E, T]`    | `di-effect-core` | Core error monad           |
| DI + error + composition | `Effect[R, E, T]` | `di-effect-core` | Core runtime + composition |
| Side effects without DI  | `IO[E, T]`        | `di-effect-fp`   | Compiles to Effect         |
| Explicit state threading | `State[S, T]`     | `di-effect-fp`   | Pure state transitions     |
| Dependency context only  | `Reader[R, T]`    | `di-effect-fp`   | Lightweight DI substitute  |
| Log accumulation only    | `Writer[W, T]`    | `di-effect-fp`   | Pure log accumulation      |

> **Note**: Effect already covers IO + Reader concerns when DI context and hooks are required.
> IO/Reader are special-purpose only.

______________________________________________________________________

## Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need compose?]) --> Q1{Error channel?}
 Q1 -->|Yes| R0[Result]
 Q1 -->|No| Q2{Need DI context?}
 Q2 -->|Yes| R1[Effect]
 Q2 -->|No| Q3{Need side effects?}
 Q3 -->|Yes| R2[IO]
 Q3 -->|No| Q4{Explicit state?}
 Q4 -->|Yes| R3[State]
 Q4 -->|No| Q5{Need env only?}
 Q5 -->|Yes| R4[Reader]
 Q5 -->|No| Q6{Log accumulation?}
 Q6 -->|Yes| R5[Writer]
 Q6 -->|No| R6[Plain functions]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class R0,R1,R2,R3,R4,R5,R6 step
 class Q1,Q2,Q3,Q4,Q5,Q6 decision
 class Start terminal
```

______________________________________________________________________

## Monad Roles and Boundaries

### Result (Core)

> **Section Goal**: Error/value channel for pure computations.

- Use when you need explicit Success/Failure without runtime context.
- Enforced in core (ADR-023), with law tests and safe combinators.

### Effect (Core)

> **Section Goal**: Composition + DI + policy/hook boundary.

- Use when you need context (`R`) and lifecycle/registry integration.
- Encapsulates IO/Reader semantics plus DI and hooks (ADR-002/003).

### IO (Extension)

> **Section Goal**: Side effects as values when DI is not needed.

Use IO when:

- You need pure, testable descriptions of effects without registry context.
- You are composing effectful operations outside DI (scripts, small libs).
- You want to defer execution and later compile to Effect.

Avoid IO when:

- You already need DI or hook policies (use Effect directly).

### State (Extension)

> **Section Goal**: Explicit state threading for pure transformations.

Use State when:

- You need deterministic state transitions without external mutable state.
- State must be part of the return type and composition.

Avoid State when:

- State is already in DI context or can be passed explicitly.

### Reader (Extension)

> **Section Goal**: Dependency context without IO.

Use Reader when:

- You want a pure, functional dependency context without registry/hook cost.
- You need simple context passing for library code.

Avoid Reader when:

- You already use DI or need lifecycle/registry integration.

### Writer (Extension)

> **Section Goal**: Accumulate logs/metrics as values.

Use Writer when:

- You want purely functional log accumulation for deterministic tests.
- You need to collect metrics without side effects.

Avoid Writer when:

- You need real-time logging/observability (use hooks/observability).

______________________________________________________________________

## Promotion Criteria (Extension -> Core)

> **Section Goal**: When to move a monad into core.

Promote only if all are true:

1. **Cross-package usage**: ≥ 3 packages depend on it (Rule of Three).
1. **Core fit**: Maps to Layer 1 only; no new runtime layers (ADR-002).
1. **Behavioral clarity**: No overlap with Result/Effect (MECE).
1. **Performance evidence**: Measured benefit or reduced allocations.
1. **Law coverage**: Functor/Monad laws validated by tests.
1. **ADR approved**: New ADR documenting scope and constraints.

______________________________________________________________________

## Testing and Observability Impact

| Monad  | Testing Benefit               | Observability Cost  | Mitigation               |
| ------ | ----------------------------- | ------------------- | ------------------------ |
| Result | Deterministic failure tests   | None                | N/A                      |
| Effect | Test with DI + hooks          | Hooks add overhead  | Use hook suppression     |
| IO     | Pure tests with deferred exec | No hooks by default | Compile to Effect        |
| State  | Deterministic state tests     | No hooks            | Wrap in Effect if needed |
| Reader | Pure context tests            | No hooks            | Wrap in Effect           |
| Writer | Deterministic log tests       | No live logging     | Emit logs later          |

______________________________________________________________________

## Minimal Examples

### IO -> Effect

```python
from di_effect_fp.io import IO

io = IO.from_callable(lambda: 1 + 1)
effect = io.to_effect()
result = effect.run({})
```

### State for Pure State Transitions

```python
from di_effect_fp.state import State


def inc(x: int) -> State[int, int]:
    return State(lambda s: (s + x, s + x))
```

______________________________________________________________________

## References

- [ADR-002: Five-Layer Effect Architecture](../../adr/accepted/adr-002-effect-five-layer.md)
- [ADR-003: Effect Standardization](../../adr/accepted/adr-003-effect-standardization.md)
- [ADR-023: Result Type Definition](../../adr/accepted/adr-023-result-type-definition.md)
- [ADR-022: Operator Overloading and Monad Laws](../../adr/accepted/adr-022-operator-overloading.md)
- [guides/reference/glossary.md](../reference/glossary.md) (Effect/Result definitions)
- [packages/di-effect-fp/README.md](../../../packages/di-effect-fp/README.md) (IO/State/Reader/Writer implementations)

______________________________________________________________________

## Version History

| Version | Date       | Change        |
| ------- | ---------- | ------------- |
| 0.1     | 2026-02-03 | Initial guide |
