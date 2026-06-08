---
id: ADR-022-operator-overloading
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-23
decision_version: 7.1
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Operator Overloading and Algebraic Laws Specification
supersedes:
superseded_by:
links:
---

# ADR-022: Operator Overloading and Algebraic Laws Specification

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-23
- **Decision Version**: 7.1
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR governs operator overloads and required algebraic laws; config
> adapter syntax sugar is governed by [ADR-021](adr-021-config-dsl-syntax-sugar.md); core method
> semantics remain primary.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use operators sparingly for short chains; prefer methods for complex flows and preserve
> algebraic laws.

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

Operator overloading can improve readability for Effect composition, but incorrect mappings can
violate Functor/Monad laws and introduce subtle bugs.

---

## Problem Statement

**Core Question**: How can operator overloading be provided without violating algebraic laws or
obscuring the primary API?

### First-Principles Requirements - Invariants

- **Lawfulness**: Operators must correspond exactly to existing combinators.
- **Primary API**: Methods remain the canonical interface.

### Functional Requirements

- Minimal operator set (map/flat_map/alt/zip only; enforced by C2).
- Type-checker compatibility.
- No runtime overhead beyond existing methods.

### Assumptions

- **Methods are canonical**: Operator overloads are thin aliases of existing methods.
- **Static typing**: Users rely on typing to interpret operator signatures.
- **Small chains**: Operators are used for short, linear compositions.

### Non-Goals

- Define concrete implementation details or performance optimizations.
- Provide migration steps or automated refactors (tracked separately).
- Replace explicit methods in complex flows; operators are optional sugar.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **TypeVar Policy**: Type variables follow [ADR-009](adr-009-type-variable-management.md).
- **Result Semantics**: Result laws follow [ADR-023](adr-023-result-type-definition.md).
- **Thread Safety**: Operators do not alter concurrency strategy
  ([ADR-012](adr-012-thread-safety.md)).
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Operator Precedence**: Python operator precedence rules govern grouping.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).

**Continued**:

- **Dependency Policy**: Operator sugar must not introduce new core dependencies.
- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../../pyproject.toml);
  avoid bespoke frameworks.
- **Dependency Versions**: Version ranges are owned by [pyproject.toml](../../../../pyproject.toml).
- **Authority**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Provide a strict, minimal operator set aligned with
Functor/Monad/Applicative/Alternative laws, accepting a breaking change to restore intuitive choice
semantics.

| Operator | Method   | Algebra             | Signature                                                      | Notes                                                 |
| -------- | -------- | ------------------- | -------------------------------------------------------------- | ----------------------------------------------------- |
| `<<`     | map      | Functor             | `Effect[R, E, T] << (T -> U) -> Effect[R, E, U]`               | Map only; keeps `\|` free for choice                  |
| `>>`     | flat_map | Monad               | `Effect[R, E, T] >> (T -> Effect[R, E, U]) -> Effect[R, E, U]` | flat_map only (no "then"); sequencing with dependency |
| `@`      | zip      | Applicative product | `Effect[R, E, T] @ Effect[R, E, U] -> Effect[R, E, (T, U)]`    | Associative up to reassociation (tuple nesting)       |
| `\|`     | alt      | Alternative         | `Effect[R, E, T] \| Effect[R, E, T] -> Effect[R, E, T]`        | Left-biased choice; lowest precedence by design       |

Breaking change: `|` no longer aliases `map`; `<<` is the only map operator. Choice/Alternative is
now `|`.

Authority: The table above is authoritative for operator meaning; formal definitions in Mathematical
Derivation derive from it.

No operator is assigned to sequencing without a value; use `.flat_map(lambda _: ...)` or `.then()`
if provided. No other operator overloads are permitted in core; any additions require a new ADR and
must satisfy C1-C6.

---

## Rationale

- **Lawfulness first**: Operators are synonyms for existing combinators; no new semantics.
- **Intuitive symbols**: `|` reads as "or else" (left-biased choice), `>>` reads as sequencing, `<<`
  reads as left-to-right mapping, `@` reads as product/pairing.
- **Precedence matches intent**: Precedence aligns with composition flow (see summary).
- **Enterprise-grade predictability**: One operator has one meaning; explicit methods remain the
  canonical interface for complex flows.
- **Migration controlled**: Breaking changes are confined to operator aliases; method APIs remain
  stable.
- **Symbol fit**: See Mathematical Derivation for why `|` is reserved for Alternative and why `+`,
  `&`, and comparisons are avoided.

---

## Selection Guidance

- Use operators for short, linear chains; prefer methods when mixing many steps or when behavior
  must be explicit.
- `<<` maps a value, `>>` flat_maps to an effect-returning function, `|` selects a fallback, `@`
  builds a product.
- For sequencing without a value, follow the Decision note (no operator; use methods).
- In production flows, keep operator chains short (2-3 steps) and switch to methods for
  auditability.
- Avoid assuming commutativity for `@` or `|`.
- Add parentheses when mixing operators; see precedence summary.

### Operator Precedence Summary

| Operator   | Python precedence group      | Meaning            |
| ---------- | ---------------------------- | ------------------ |
| `@`        | Multiplicative (same as `*`) | Product / zip      |
| `<<`, `>>` | Shift                        | Map / flat_map     |
| `\|`       | Bitwise OR                   | Alternative choice |

Order among these operators: `@` > `<<`/`>>` > `|`.

Example: `a @ b >> f | g` parses as `((a @ b) >> f) | g`.

---

## Architecture Boundary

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

**Isolation Mechanism**: Operators are thin aliases; method APIs remain canonical and unchanged.

---

## Impact Assessment

### Advantages

- **Readability**: `|` expresses choice/fallback directly; `>>` expresses sequencing.
- **Correctness**: Lawful, single-meaning operator mapping with explicit identity elements.
- **Predictability**: Precedence aligns with intended grouping; methods remain canonical.

### Risks and Mitigations

| Risk                                        | Impact                                | Level  | Mitigation                                                             |
| ------------------------------------------- | ------------------------------------- | ------ | ---------------------------------------------------------------------- |
| Breaking change (`\|` remapped, `<<` added) | Migration cost                        | High   | Provide migration guide and deprecations (separate migration doc)      |
| Operator misuse                             | Reduced clarity                       | Medium | Document operator mappings and prefer methods                          |
| Precedence surprises                        | Wrong grouping                        | Medium | Require parentheses; recommend methods in complex chains               |
| `empty` error typing                        | Type mismatch in strict type checkers | Medium | Constrain `E` to include `EmptyError` or expose `Union[E, EmptyError]` |
| Symbol overload (`\|` vs unions/merges)     | Semantic confusion                    | Low    | Keep operator set minimal and document scope                           |
| `@` reassociation                           | Type confusion                        | Low    | Provide `.zip()` and optional tuple flatten helpers                    |

### Performance Conclusion

No performance checks yet. Targets are defined in "Performance and Stability Targets" and enforced
at implementation stage.

**Acceptance**: Implementation stage only.

1. Operator dispatch and overhead targets meet CI performance checks.
1. Property tests validate Functor/Monad/Applicative/Alternative laws.
1. Operator mappings remain 1:1 with method combinators.

---

## Alternatives

Selection is based on lawfulness, precedence, and operator semantics in Python.

| Option                                              | Assessment                                                                          | Conclusion  |
| --------------------------------------------------- | ----------------------------------------------------------------------------------- | ----------- |
| Keep `\|` for map and leave Alternative method-only | Avoids breaking change but choice reads wrong and `\|` conflicts with unions/merges | Not adopted |
| Use `&` for Alternative                             | Precedence is higher but semantics suggest commutative intersection                 | Not adopted |
| Use `>=` for flat_map                               | Comparison semantics and chaining ambiguity                                         | Not adopted |
| No operators                                        | Lower readability                                                                   | Not adopted |

---

## References

- [ADR-002](adr-002-effect-five-layer.md): Five-layer effect architecture
- [ADR-003](adr-003-effect-standardization.md): Effect standardization
- [ADR-023](adr-023-result-type-definition.md): Result type definition
- [ADR-021](adr-021-config-dsl-syntax-sugar.md): Configuration Adapter and Syntax Sugar
  Specification

---

## Appendix

### Design Prototypes - Representative Examples

#### Operator Wiring Sketch - Illustrative Only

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

Notes:

- Operators are thin aliases; methods remain the canonical interface.

### Mathematical Derivation

#### Algebraic Model

We model the effect as:

- Sync: `Effect[R, E, T] ~= R -> Result[E, T]`
- Async: `Effect[R, E, T] ~= R -> Awaitable[Result[E, T]]` (executed via AsyncInjector)

For operator laws, only the `Result` layer matters; the context and execution strategy are opaque.

Note: `R` is the context parameter and is threaded unchanged by all operators.

Result is assumed as `Result[E, T] = Failure(E) | Success(T)` (see
[ADR-023](adr-023-result-type-definition.md)).

Async note: the laws apply to the Result value after awaiting;
[`AsyncInjector`][implementation-asyncio-implementation] does not alter operator semantics.

Definitions:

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

Alternative identity and choice:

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

Type note: `empty` uses a dedicated sentinel error; preserve type safety by constraining `E` to
include `EmptyError` or by exposing `Effect[R, Union[E, EmptyError], T]` at the API edge.

Applicative product:

```text
zip : Effect[R, E, T] -> Effect[R, E, U] -> Effect[R, E, (T, U)]
zip m n = flat_map (lambda a: map (lambda b: (a, b)) n) m
```

Product laws (up to isomorphism):

- Associativity: `(m @ n) @ p` ~ `m @ (n @ p)` via tuple reassociation
  `((a, b), c) \<-> (a, (b, c))`.
- Unit: `pure(())` is a left/right unit via `((), a) \<-> a` and `(a, ()) \<-> a`.
- Not commutative in general; evaluation order is left-to-right by definition.

#### Laws - Proof Sketches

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

Alternative identity and associativity:

- `empty | m = m`
- `m | empty = m`
- `(m | n) | p = m | (n | p)`

Note: `fail(error)` is not the identity element; `empty` must be unique.

Non-commutativity (counterexample):
`Effect.pure(1) | Effect.pure(2) != Effect.pure(2) | Effect.pure(1)`

Alternative associativity (sketch): because `alt` evaluates the left operand and only evaluates the
right on `Failure`, both `(m | n) | p` and `m | (n | p)` try `m`, then `n`, then `p`, and return the
first `Success`.

#### Operator Selection Constraints

- **C1 Lawfulness**: operator must be an alias of an existing combinator.
- **C2 Minimality**: only map/flat_map/alt/zip are operator candidates.
- **C3 Precedence**: prefer grouping that matches typical composition flow.
- **C4 Semantic fit**: avoid symbols that imply commutativity for left-biased choice.
- **C5 Compatibility**: avoid conflicts with Python built-ins and typing syntax.
- **C6 Single meaning**: no operator may carry two different type signatures.

#### Derivation Steps - From Invariants to Design

1. Lawfulness + primary API -> operators alias existing combinators only.
1. Minimality + precedence constraints -> keep the set to map/flat_map/alt/zip.
1. Semantic fit + compatibility -> choose `<<`, `>>`, `@`, `|` and avoid `+`, `&`, `>=`.

#### Why Not `&` or `+` for Alternative?

Alternative is associative with an identity element but is generally not commutative. Using `&` or
`+` is misleading:

1. `&` suggests intersection/conjunction and is commonly assumed commutative.
1. `+` strongly implies commutativity in Python, which Alternative does not satisfy.
1. `&` has higher precedence than `|`, which makes fallback group too tightly in chains.

#### Why Not `|` for map?

1. `|` reads as choice in Python and now matches Alternative.
1. `|` is used for unions and merges in modern Python; using it for map adds noise.
1. Using `<<` for map keeps `|` semantically aligned with "or else".

### Non-Operator Magic Methods

- Optional ergonomics (not part of the algebraic set):
- `__call__` (alias `.run()`), `__getitem__` (read-only resolve), `__await__` (async).
- These must be thin aliases and must not introduce new composition semantics.
- These are accessors, not combinators; they do not count toward operator choices.
- Avoid `__bool__`, `__len__`, `__iter__`, `__contains__` to prevent implicit control-flow
  semantics.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 7.1     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 6.0     | 2026-01-23 | Accepted     | Initial minimal operator set                    | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-asyncio-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
