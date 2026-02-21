# Monad Decision Guide

- **Version**: 0.1
- **Last Updated**: 2026-02-03
- **Scope**: di-effect-core / di-effect-fp / monad selection
- **Audience**: architects, library designers, advanced users
- **Status**: Active
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Section Goal**: Decide when IO/State/Reader/Writer monads are necessary beyond core Result/Effect, and where they live.

______________________________________________________________________

## 1. Decision Summary

| Need                     | Use               | Location         | Notes                      |
| ------------------------ | ----------------- | ---------------- | -------------------------- |
| Error/value channel      | `Result[E, T]`    | `di-effect-core` | Core error monad           |
| DI + error + composition | `Effect[R, E, T]` | `di-effect-core` | Core runtime + composition |
| Side effects without DI  | `IO[E, T]`        | `di-effect-fp`   | Compiles to Effect         |
| Explicit state threading | `State[S, T]`     | `di-effect-fp`   | Pure state transitions     |
| Dependency context only  | `Reader[R, T]`    | `di-effect-fp`   | Lightweight DI substitute  |
| Log accumulation only    | `Writer[W, T]`    | `di-effect-fp`   | Pure log accumulation      |

> **Note**: Effect already covers IO + Reader concerns when DI context and hooks are required. IO/Reader are special-purpose only.

______________________________________________________________________

## 2. Decision Tree

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

## 3. Monad Roles and Boundaries

### 3.1 Result (Core)

> **Section Goal**: Error/value channel for pure computations.

- Use when you need explicit Success/Failure without runtime context.
- Enforced in core (ADR-023), with law tests and safe combinators.

### 3.2 Effect (Core)

> **Section Goal**: Composition + DI + policy/hook boundary.

- Use when you need context (`R`) and lifecycle/registry integration.
- Encapsulates IO/Reader semantics plus DI and hooks (ADR-002/003).

### 3.3 IO (Extension)

> **Section Goal**: Side effects as values when DI is not needed.

Use IO when:

- You need pure, testable descriptions of effects without registry context.
- You are composing effectful operations outside DI (scripts, small libs).
- You want to defer execution and later compile to Effect.

Avoid IO when:

- You already need DI or hook policies (use Effect directly).

### 3.4 State (Extension)

> **Section Goal**: Explicit state threading for pure transformations.

Use State when:

- You need deterministic state transitions without external mutable state.
- State must be part of the return type and composition.

Avoid State when:

- State is already in DI context or can be passed explicitly.

### 3.5 Reader (Extension)

> **Section Goal**: Dependency context without IO.

Use Reader when:

- You want a pure, functional dependency context without registry/hook cost.
- You need simple context passing for library code.

Avoid Reader when:

- You already use DI or need lifecycle/registry integration.

### 3.6 Writer (Extension)

> **Section Goal**: Accumulate logs/metrics as values.

Use Writer when:

- You want purely functional log accumulation for deterministic tests.
- You need to collect metrics without side effects.

Avoid Writer when:

- You need real-time logging/observability (use hooks/observability).

______________________________________________________________________

## 4. Promotion Criteria (Extension -> Core)

> **Section Goal**: When to move a monad into core.

Promote only if all are true:

1. **Cross-package usage**: ≥ 3 packages depend on it (Rule of Three).
1. **Core fit**: Maps to Layer 1 only; no new runtime layers (ADR-002).
1. **Behavioral clarity**: No overlap with Result/Effect (MECE).
1. **Performance evidence**: Measured benefit or reduced allocations.
1. **Law coverage**: Functor/Monad laws validated by tests.
1. **ADR approved**: New ADR documenting scope and constraints.

______________________________________________________________________

## 5. Testing and Observability Impact

| Monad  | Testing Benefit               | Observability Cost  | Mitigation               |
| ------ | ----------------------------- | ------------------- | ------------------------ |
| Result | Deterministic failure tests   | None                | N/A                      |
| Effect | Test with DI + hooks          | Hooks add overhead  | Use hook suppression     |
| IO     | Pure tests with deferred exec | No hooks by default | Compile to Effect        |
| State  | Deterministic state tests     | No hooks            | Wrap in Effect if needed |
| Reader | Pure context tests            | No hooks            | Wrap in Effect           |
| Writer | Deterministic log tests       | No live logging     | Emit logs later          |

______________________________________________________________________

## 6. Minimal Examples

### 6.1 IO -> Effect

```python
from di_effect_fp.io import IO

io = IO.from_callable(lambda: 1 + 1)
effect = io.to_effect()
result = effect.run({})
```

### 6.2 State for Pure State Transitions

```python
from di_effect_fp.state import State

def inc(x: int) -> State[int, int]:
    return State(lambda s: (s + x, s + x))
```

______________________________________________________________________

## References

- ADR-002: Five-Layer Effect Architecture
- ADR-003: Effect Standardization
- ADR-023: Result Type Definition
- ADR-022: Operator Overloading and Monad Laws
- guides/reference/03_GLOSSARY.md (Effect/Result definitions)
- packages/di-effect-fp (IO/State/Reader/Writer implementations)

______________________________________________________________________

## Version History

| Version | Date       | Change        |
| ------- | ---------- | ------------- |
| 0.1     | 2026-02-03 | Initial guide |
