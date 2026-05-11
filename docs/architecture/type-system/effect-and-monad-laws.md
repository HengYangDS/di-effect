---
Status: stable
Date: 2026-04-14
---

# Layer 1: Effect and Monad Laws

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Type System Specification](../type-system.md)
- **Back**: [Type System Specification](../type-system.md)

## Layer 1: Effect - pure composition

> **Section Goal**: Define the pure functional Effect type, implement monad laws, and avoid
> dependency on the DI injector.

### Design principles - ADR-002

The Effect layer is a **pure functional abstraction** and does not depend on the DI injector:

```python
from typing import Callable
from typing_extensions import TypeAlias

from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T

Effect: TypeAlias = Callable[[R], Result[E, T]]  # ctx + Result composition
```

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph EffectCore["Effect Core"]
 direction TB
 Pure["pure: T->Effect"]
 Map["map: T->U"]
 FlatMap["flat_map: T->Eff"]
 Run["run: R->Result"]
 end
 subgraph MonadLaws["Monad Laws"]
 direction TB
 Left["Left identity"]
 Right["Right identity"]
 Assoc["Associativity"]
 end
 Pure --> Map
 Map --> FlatMap
 FlatMap --> Run
 FlatMap -.validate.-> Left
 FlatMap -.validate.-> Right
 FlatMap -.validate.-> Assoc
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class Pure,Map,FlatMap,Run layer1
 class Left,Right,Assoc layer2
```

#### Diagram highlights

1. **Four monad operations**: pure lifts values, map transforms, flat_map chains, run executes.
1. **Law validation**: left identity, right identity, associativity guarantee correctness.
1. **Independent design**: Effect does not depend on the DI injector, preserving pure semantics.
1. **Strong composition**: flat_map enables chainable computation.

**Key takeaway**: Pure compositional abstraction (ctx + Result).

**Key properties**:

| Property      | Description                         | Validation     |
| ------------- | ----------------------------------- | -------------- |
| Monad laws    | Left/right identity + associativity | Unit tests     |
| Independence  | No Injector references              | Type checking  |
| Correctness   | flat_map returns Effect[R, E, U]    | Type signature |
| Async support | AsyncInjector handles execution     | ADR-010        |

#### Full type definition

**Core type signatures**:

| Method     | Type signature                              | Description         |
| ---------- | ------------------------------------------- | ------------------- |
| `pure`     | `T -> Effect[R, E, T]`                      | Value lift          |
| `map`      | `(T -> U) -> Effect[R, E, U]`               | Functor map         |
| `flat_map` | `(T -> Effect[R, E, U]) -> Effect[R, E, U]` | Monad flat_map      |
| `run`      | `R -> Result[E, T]`                         | Execute computation |

**Effect implementation** (\<= 30 lines of core code):

```python
"""Effect[R, E, T] - pure composition (ctx + Result)
ADR-002: separate Effect architecture
ADR-001: frozen for immutability
ADR-023: Result semantics
"""

from typing import Generic, Callable, TypeVar
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T

U = TypeVar("U")


@frozen(slots=True)
class Effect(Generic[R, E, T]):
    """Pure composition of ctx + Result."""

    _fn: Callable[[R], Result[E, T]]

    @classmethod
    def pure(cls, value: T) -> "Effect[R, E, T]":
        """Value lift: T -> Effect[R, E, T]."""
        return cls(lambda _ctx: Result.success(value))

    def map(self, f: Callable[[T], U]) -> "Effect[R, E, U]":
        """Functor map: (T -> U) -> Effect[R, E, U]."""

        def _mapped(ctx: R) -> Result[E, U]:
            return self._fn(ctx).map(f)

        return Effect(_mapped)

    def flat_map(self, f: Callable[[T], "Effect[R, E, U]"]) -> "Effect[R, E, U]":
        """Monad flat_map: (T -> Effect[R, E, U]) -> Effect[R, E, U]."""

        def _chained(ctx: R) -> Result[E, U]:
            result = self._fn(ctx)
            if result.is_success():
                return f(result.value)._fn(ctx)
            return result

        return Effect(_chained)

    def run(self, ctx: R) -> Result[E, T]:
        """Execute computation: Effect[R, E, T] -> Result[E, T]."""
        return self._fn(ctx)
```

> **Tip**: The full implementation includes apply, sequence, traverse, and more. See the source.

**Note**: Async execution is handled by AsyncInjector, together with explicit boundaries such as
`safe/attempt` in `di_effect_core.result.safe`. Async Effect types are not in core.

#### Monad law validation

**Three laws**:

| Law            | Formula                                                               | Meaning                              |
| -------------- | --------------------------------------------------------------------- | ------------------------------------ |
| Left identity  | `pure(a).flat_map(f) == f(a)`                                         | pure does not change computation     |
| Right identity | `m.flat_map(pure) == m`                                               | pure is the right identity           |
| Associativity  | `m.flat_map(f).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))` | Order of composition does not matter |

**Test code** (\<= 25 lines):

```python
## Left identity

from typing import Any
from di_effect_core.runtime.effect import Effect


def test_left_identity() -> Any:
    ctx: dict = {}

    def f(x: int) -> Effect[dict, Exception, int]:
        return Effect.pure(x * 2)

    assert Effect.pure(10).flat_map(f).run(ctx) == f(10).run(ctx)


## Right identity


def test_right_identity() -> Any:
    ctx: dict = {}
    m = Effect.pure(42)
    assert m.flat_map(Effect.pure).run(ctx) == m.run(ctx)


## Associativity


def test_associativity() -> Any:
    ctx: dict = {}

    def f(x: int) -> Effect[dict, Exception, int]:
        return Effect.pure(x + 1)

    def g(x: int) -> Effect[dict, Exception, int]:
        return Effect.pure(x * 2)

    m = Effect.pure(10)
    left = m.flat_map(f).flat_map(g)
    right = m.flat_map(lambda x: f(x).flat_map(g))

    assert left.run(ctx) == right.run(ctx)
```
