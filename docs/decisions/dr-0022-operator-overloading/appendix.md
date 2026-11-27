---
subject: di-effect:decision:dr-0022:appendix
role: explanation
state: canonical
relations:
  part_of: ../dr-0022-operator-overloading.md
---

# DR-0022 Appendix

This page holds the boundary diagram, the operator definitions, the law sketches and the selection
constraints of [DR-0022](../dr-0022-operator-overloading.md). They illustrate the decision and add
nothing to it. The code owns the real operators:
[`runtime/effect.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/effect.py).

## Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Methods["Core methods"]:::core
 Operators["Operator aliases"]:::core
 Methods --> Operators
 end
 subgraph User["User layer"]
 direction TB
 Chains["Operator chains"]:::user
 Explicit["Explicit chains"]:::user
 end
 Operators --> Chains
 Methods --> Explicit
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

## Operator wiring

Illustrative only. The kept type defines these four methods with these bodies.

```python
from typing import Any


class Effect:
    def __lshift__(self, f: Any) -> Any:
        return self.map(f)

    def __rshift__(self, f: Any) -> Any:
        return self.flat_map(f)

    def __or__(self, other: Any) -> Any:
        return self.alt(other)

    def __matmul__(self, other: Any) -> Any:
        return self.zip(other)
```

## Algebraic model

The effect is modeled as a context function to a Result: `Effect[R, E, T] ~= R -> Result[E, T]`, and
in the asynchronous form as the same function to an awaitable Result. For the operator laws only the
Result layer matters, and the context and the execution strategy stay opaque. `R` is the context
parameter, and every operator threads it unchanged. Result is
`Result[E, T] = Failure(E) | Success(T)`, per
[DR-0023](../dr-0023-result-type-definition.md). In the asynchronous form the laws apply to the
Result value after awaiting, and `AsyncInjector` does not alter the operator semantics.

### Definitions

```text
map : (T -> U) -> Effect[R, E, T] -> Effect[R, E, U]
map f m = Effect(lambda ctx: map_result f (run m ctx))

flat_map : (T -> Effect[R, E, U]) -> Effect[R, E, T] -> Effect[R, E, U]
flat_map f m = Effect(lambda ctx:
    match run m ctx with
    Failure e -> Failure e
    Success a -> run (f a) ctx
)

pure : T -> Effect[R, E, T]
pure a = Effect(lambda _: Success(a))
```

### Alternative identity and choice

```text
empty : Effect[R, E, T]
empty = Effect(lambda _: Failure(EmptyError()))

alt : Effect[R, E, T] -> Effect[R, E, T] -> Effect[R, E, T]
alt m n = Effect(lambda ctx:
    match run m ctx with
    Failure _ -> run n ctx
    Success a -> Success(a)
)
```

The empty alternative uses a dedicated sentinel error. It keeps type safety by constraining `E` to
include that error, or by exposing the union of `E` and the sentinel error at the API edge.

### Applicative product

```text
zip : Effect[R, E, T] -> Effect[R, E, U] -> Effect[R, E, (T, U)]
zip m n = flat_map (lambda a: map (lambda b: (a, b)) n) m
```

The product laws hold up to isomorphism: associativity through tuple reassociation from a pair of
pairs to a nested pair, a unit from the empty tuple, and no general commutativity, because the
evaluation order is left to right by definition.

## Law sketches

Functor identity:

```text
map id m
= Effect(lambda ctx: map_result id (run m ctx))
= Effect(lambda ctx: run m ctx)
= m
```

Functor composition:

```text
map g (map f m)
= Effect(lambda ctx: map_result g (map_result f (run m ctx)))
= Effect(lambda ctx: map_result (lambda x: g(f(x))) (run m ctx))
= map (lambda x: g(f(x))) m
```

Monad left identity:

```text
flat_map f (pure a)
= Effect(lambda ctx: run (f a) ctx)
= f a
```

Monad right identity:

```text
flat_map pure m
= Effect(lambda ctx:
    match run m ctx with
    Failure e -> Failure e
    Success a -> run (pure a) ctx)
= Effect(lambda ctx: run m ctx)
= m
```

Monad associativity (sketch):

```text
flat_map g (flat_map f m) = flat_map (lambda x: flat_map g (f x)) m
```

Alternative identity and associativity hold for the empty alternative and for choice, and a failure
value is not the identity element; the empty alternative must be unique. Non-commutativity shows in
a counterexample: a pure value chosen against another pure value gives the left one either way the
operands are written, so the two orders differ.

Alternative associativity holds because the choice evaluates the left operand and evaluates the
right one only on a failure, so both groupings try the first, then the second, then the third, and
return the first success.

## Operator selection constraints

- C1 lawfulness: an operator is an alias of an existing combinator.
- C2 minimality: only map, flat_map, alt and zip are operator candidates.
- C3 precedence: the grouping should match a typical composition flow.
- C4 semantic fit: avoid a symbol that implies commutativity for a left-biased choice.
- C5 compatibility: avoid a conflict with a Python built-in or with typing syntax.
- C6 single meaning: no operator carries two different type signatures.

## Why not `&` or `+` for Alternative

The alternative is associative with an identity element and is generally not commutative. `&` or `+`
misleads: `&` suggests intersection or conjunction and is commonly assumed commutative; `+` strongly
implies commutativity in Python; and `&` binds tighter than `|`, which groups a fallback too tightly
in a chain.

## Why not `|` for map

`|` reads as choice in Python and now matches the alternative. `|` serves unions and merges in modern
Python, so using it for map adds noise. Using `<<` for map keeps `|` semantically aligned with or
else.

## Non-operator magic methods

Three optional ergonomics stay outside the algebraic set: a call that aliases the run method, an item
read that resolves a dependency read-only, and an await for the asynchronous form. Each must be a
thin alias and must not introduce new composition semantics. They are accessors, not combinators,
and do not count toward the operator choices. The core avoids a boolean, a length, an iteration and
a containment method, which would allow implicit control flow.
