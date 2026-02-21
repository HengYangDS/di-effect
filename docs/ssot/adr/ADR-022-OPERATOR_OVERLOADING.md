# ADR-022: Operator Overloading and Algebraic Laws Specification

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-23
- **Updated**: 2026-01-26
- **Latest Version**: 7.1
- **Scope**: di-effect-core / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR governs operator overloads and required algebraic laws; config adapter syntax sugar is governed by ADR-021; core method semantics remain primary.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use operators sparingly for short chains; prefer methods for complex flows and preserve algebraic laws.

______________________________________________________________________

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
- [Version History](#version-history)

______________________________________________________________________

## Background

Operator overloading can improve readability for Effect composition, but incorrect mappings can violate Functor/Monad laws and introduce subtle bugs.

______________________________________________________________________

## Problem Statement

**Core Question**: How can operator overloading be provided without violating algebraic laws or obscuring the primary API?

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

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **TypeVar Policy**: Type variables follow ADR-009.
- **Result Semantics**: Result laws follow ADR-023.
- **Thread Safety**: Operators do not alter concurrency strategy (ADR-012).
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Operator Precedence**: Python operator precedence rules are SSOT for grouping.
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009).
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).

**Continued**:

- **Dependency Policy**: Operator sugar must not introduce new core dependencies.
- **Dependency reuse**: Prefer mature packages in `pyproject.toml`; avoid bespoke frameworks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Provide a strict, minimal operator set aligned with Functor/Monad/Applicative/Alternative laws, accepting a breaking change to restore intuitive choice semantics.

| Operator        | Method   | Algebra             | Signature                                                          | Notes                                                 |
| --------------- | -------- | ------------------- | ------------------------------------------------------------------ | ----------------------------------------------------- |
| `<<`            | map      | Functor             | `Effect[R, E, T] << (T -> U) -> Effect[R, E, U]`                   | Map only; keeps <code>\|</code> free for choice       |
| `>>`            | flat_map | Monad               | `Effect[R, E, T] >> (T -> Effect[R, E, U]) -> Effect[R, E, U]`     | flat_map only (no "then"); sequencing with dependency |
| `@`             | zip      | Applicative product | `Effect[R, E, T] @ Effect[R, E, U] -> Effect[R, E, (T, U)]`        | Associative up to reassociation (tuple nesting)       |
| <code>\|</code> | alt      | Alternative         | <code>Effect[R, E, T] \| Effect[R, E, T] -> Effect[R, E, T]</code> | Left-biased choice; lowest precedence by design       |

Breaking change: <code>|</code> no longer aliases `map`; `<<` is the only map operator. Choice/Alternative is now <code>|</code>.

SSOT: The table above is authoritative for operator meaning; formal definitions in Appendix A derive from it.

No operator is assigned to sequencing without a value; use `.flat_map(lambda _: ...)` or `.then()` if provided.
No other operator overloads are permitted in core; any additions require a new ADR and must satisfy C1-C6.

______________________________________________________________________

## Rationale

- **Lawfulness first**: Operators are synonyms for existing combinators; no new semantics.
- **Intuitive symbols**: <code>|</code> reads as "or else" (left-biased choice), `>>` reads as sequencing, `<<` reads as left-to-right mapping, `@` reads as product/pairing.
- **Precedence matches intent**: Precedence aligns with composition flow (see summary).
- **Enterprise-grade predictability**: One operator has one meaning; explicit methods remain the canonical interface for complex flows.
- **Migration controlled**: Breaking changes are confined to operator aliases; method APIs remain stable.
- **Symbol fit**: See Appendix A (Mathematical Derivation) for why <code>|</code> is reserved for Alternative and why `+`, `&`, and comparisons are avoided.

______________________________________________________________________

## Selection Guidance

- Use operators for short, linear chains; prefer methods when mixing many steps or when behavior must be explicit.
- `<<` maps a value, `>>` flat_maps to an effect-returning function, <code>|</code> selects a fallback, `@` builds a product.
- For sequencing without a value, follow the Decision note (no operator; use methods).
- In production flows, keep operator chains short (2-3 steps) and switch to methods for auditability.
- Avoid assuming commutativity for `@` or <code>|</code>.
- Add parentheses when mixing operators; see precedence summary.

### Operator Precedence Summary

| Operator        | Python precedence group      | Meaning            |
| --------------- | ---------------------------- | ------------------ |
| `@`             | Multiplicative (same as `*`) | Product / zip      |
| `<<`, `>>`      | Shift                        | Map / flat_map     |
| <code>\|</code> | Bitwise OR                   | Alternative choice |

Order among these operators: `@` > `<<`/`>>` > <code>|</code>.

Example: <code>a @ b >> f | g</code> parses as <code>((a @ b) >> f) | g</code>.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

## Impact Assessment

### Advantages

- **Readability**: <code>|</code> expresses choice/fallback directly; `>>` expresses sequencing.
- **Correctness**: Lawful, single-meaning operator mapping with explicit identity elements.
- **Predictability**: Precedence aligns with intended grouping; methods remain canonical.

### Risks and Mitigations

| Risk                                                   | Impact                                | Level  | Mitigation                                                             |
| ------------------------------------------------------ | ------------------------------------- | ------ | ---------------------------------------------------------------------- |
| Breaking change (<code>\|</code> remapped, `<<` added) | Migration cost                        | High   | Provide migration guide and deprecations (separate migration doc)      |
| Operator misuse                                        | Reduced clarity                       | Medium | Document operator mappings and prefer methods                          |
| Precedence surprises                                   | Wrong grouping                        | Medium | Require parentheses; recommend methods in complex chains               |
| `empty` error typing                                   | Type mismatch in strict type checkers | Medium | Constrain `E` to include `EmptyError` or expose `Union[E, EmptyError]` |
| Symbol overload (<code>\|</code> vs unions/merges)     | Semantic confusion                    | Low    | Keep operator set minimal and document scope                           |
| `@` reassociation                                      | Type confusion                        | Low    | Provide `.zip()` and optional tuple flatten helpers                    |

### Performance Conclusion

No performance checks yet. Targets are defined in "Performance and Stability Targets" and enforced at implementation stage.

**Acceptance**: Implementation stage only.

1. Operator dispatch and overhead targets meet CI performance checks.
1. Property tests validate Functor/Monad/Applicative/Alternative laws.
1. Operator mappings remain 1:1 with method combinators.

______________________________________________________________________

## Alternatives

Selection is based on lawfulness, precedence, and operator semantics in Python.

| Option                                                         | Assessment                                                                                     | Conclusion  |
| -------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ----------- |
| Keep <code>\|</code> for map and leave Alternative method-only | Avoids breaking change but choice reads wrong and <code>\|</code> conflicts with unions/merges | Not adopted |
| Use `&` for Alternative                                        | Precedence is higher but semantics suggest commutative intersection                            | Not adopted |
| Use `>=` for flat_map                                          | Comparison semantics and chaining ambiguity                                                    | Not adopted |
| No operators                                                   | Lower readability                                                                              | Not adopted |

______________________________________________________________________

## References

- **ADR-002**: Five-layer effect architecture
- **ADR-003**: Effect standardization
- **ADR-023**: Result type definition
- **ADR-021**: Configuration Adapter and Syntax Sugar Specification

______________________________________________________________________

## Appendix

### A. Design Prototypes - Representative Examples

#### A1. Operator Wiring Sketch - Illustrative Only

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

### B. Mathematical Derivation

#### Algebraic Model

We model the effect as:

- Sync: `Effect[R, E, T] ~= R -> Result[E, T]`
- Async: `Effect[R, E, T] ~= R -> Awaitable[Result[E, T]]` (executed via AsyncInjector)

For operator laws, only the `Result` layer matters; the context and execution strategy are opaque.

Note: `R` is the context parameter and is threaded unchanged by all operators.

Result is assumed as <code>Result[E, T] = Failure(E) | Success(T)</code> (see ADR-023).

Async note: the laws apply to the Result value after awaiting; AsyncInjector does not alter operator semantics.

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

Type note: `empty` uses a dedicated sentinel error; preserve type safety by constraining
`E` to include `EmptyError` or by exposing `Effect[R, Union[E, EmptyError], T]` at the API edge.

Applicative product:

```text
zip : Effect[R, E, T] -> Effect[R, E, U] -> Effect[R, E, (T, U)]
zip m n = flat_map (lambda a: map (lambda b: (a, b)) n) m

```

Product laws (up to isomorphism):

- Associativity: <code>(m @ n) @ p</code> ~ <code>m @ (n @ p)</code> via tuple reassociation <code>((a, b), c) \<-> (a, (b, c))</code>.
- Unit: <code>pure(())</code> is a left/right unit via <code>((), a) \<-> a</code> and <code>(a, ()) \<-> a</code>.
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

- <code>empty | m = m</code>
- <code>m | empty = m</code>
- <code>(m | n) | p = m | (n | p)</code>

Note: `fail(error)` is not the identity element; `empty` must be unique.

Non-commutativity (counterexample): <code>Effect.pure(1) | Effect.pure(2) != Effect.pure(2) | Effect.pure(1)</code>

Alternative associativity (sketch): because `alt` evaluates the left operand and only
evaluates the right on `Failure`, both <code>(m | n) | p</code> and <code>m | (n | p)</code>
try `m`, then `n`, then `p`, and return the first `Success`.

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
1. Semantic fit + compatibility -> choose `<<`, `>>`, `@`, <code>|</code> and avoid `+`, `&`, `>=`.

#### Why Not `&` or `+` for Alternative?

Alternative is associative with an identity element but is generally not commutative.
Using `&` or `+` is misleading:

1. `&` suggests intersection/conjunction and is commonly assumed commutative.
1. `+` strongly implies commutativity in Python, which Alternative does not satisfy.
1. `&` has higher precedence than <code>|</code>, which makes fallback group too tightly in chains.

#### Why Not <code>|</code> for map?

1. <code>|</code> reads as choice in Python and now matches Alternative.
1. <code>|</code> is used for unions and merges in modern Python; using it for map adds noise.
1. Using `<<` for map keeps <code>|</code> semantically aligned with "or else".

### C. Non-Operator Magic Methods

- Optional ergonomics (not part of the algebraic set):
- `__call__` (alias `.run()`), `__getitem__` (read-only resolve), `__await__` (async).
- These must be thin aliases and must not introduce new composition semantics.
- These are accessors, not combinators; they do not count toward operator choices.
- Avoid `__bool__`, `__len__`, `__iter__`, `__contains__` to prevent implicit control-flow semantics.

______________________________________________________________________

## Version History

| Version | Date       | Change                                          |
| ------- | ---------- | ----------------------------------------------- |
| 7.1     | 2026-01-26 | Centralize ADR budget targets in BENCHMARK_SPEC |
| 6.0     | 2026-01-23 | Initial minimal operator set                    |
