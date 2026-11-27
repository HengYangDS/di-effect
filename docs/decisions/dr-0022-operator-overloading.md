---
subject: di-effect:decision:dr-0022
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/runtime/effect.py
    - ../../packages/di-effect-core/src/di_effect_core/computation/core.py
decision_id: DR-0022
decision_status: accepted
owner: architecture-committee
date: 2026-01-23
decision_changed: 2026-01-26
record_reviewed: 2026-11-15
---

# DR-0022: Operator Overloading and Algebraic Laws Specification

## Context

Operator overloading improves the readability of an effect composition, and an operator that is
mapped carelessly breaks the functor and monad laws, so it hides its bugs. The question is how the
core can offer operators without violating the laws or obscuring the method API.

Two invariants shape the answer:

- Lawfulness: an operator corresponds exactly to an existing combinator.
- Primary API: the methods remain the canonical interface.

The record also requires three properties:

- A minimal operator set: only map, flat_map, alt and zip are candidates.
- Type-checker compatibility.
- No runtime overhead beyond the existing methods.

It rests on three assumptions:

- The methods are canonical, and an operator overload is a thin alias of one.
- Users read the operator signatures through the type checker.
- Operators serve short, linear compositions.

It sets three non-goals: it does not define implementation details or performance optimizations, it
provides no migration steps or automated refactors, which are tracked separately, and it does not
replace explicit methods in complex flows, because operators are optional sugar.

Other owners set the constraints:

- Type variables follow [DR-0009](dr-0009-type-variable-management.md) and the Result laws follow
  [DR-0023](dr-0023-result-type-definition.md). The operators do not change the concurrency strategy
  of [DR-0012](dr-0012-thread-safety.md).
- Python 3.12 is the runtime floor, and the code also runs on 3.13 and 3.14. Each package manifest
  declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on
  the three interpreters.
- Python operator precedence governs grouping.
- Typing names come from the standard library, and runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)).
- Value objects are `attrs` classes with `attrs.frozen`, and no package imports `dataclasses`.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds that rule.
- Operator sugar introduces no new core dependency. Dependency ranges live in each package manifest
  and are pinned by `uv.lock`.

The record governs operator overloads and the algebraic laws they carry. The syntax sugar of the
configuration adapter belongs to [DR-0021](dr-0021-config-dsl-syntax-sugar.md), and method semantics
stay primary.

## Decision

The core provides a strict and minimal operator set that follows the functor, monad, applicative and
alternative laws. Restoring the intuitive choice semantics requires a breaking change, which the
record accepts.

| Operator | Method   | Algebra             | Notes                                                |
| -------- | -------- | ------------------- | ---------------------------------------------------- |
| `<<`     | map      | Functor             | Map only, and `\|` stays free for choice             |
| `>>`     | flat_map | Monad               | flat_map only, no then; sequencing with a dependency |
| `@`      | zip      | Applicative product | Associative up to reassociation of the tuple nesting |
| `\|`     | alt      | Alternative         | Left-biased choice, with the lowest precedence       |

The table is authoritative for the operator meanings, and the formal definitions in the
[appendix](dr-0022-operator-overloading/appendix.md) derive from it. The four signatures take a
function, a function to an effect, and a second effect, and return an effect; `<<` and `>>` carry
the type parameters of both sides.

The breaking change: `|` no longer aliases map, `<<` is the only map operator, and `|` is the choice
operator.

Four rules follow. No operator is assigned to sequencing without a value, so code chains flat_map
with a function that ignores its argument, or calls a then method where the type provides one; no
other operator overload is permitted in the core; an addition needs a new record and must satisfy
the six selection constraints, C1 to C6, listed in the
[appendix](dr-0022-operator-overloading/appendix.md); and the precedence order is `@`, then `<<` and
`>>`, then `|`, so a chain of a product, a flat_map and a choice groups as the product first, then
the flat_map, then the choice.

Five reasons support the choice:

- Lawfulness first: an operator is a synonym of an existing combinator and carries no new semantics.
- Intuitive symbols: `|` reads as or else, `>>` as sequencing, `<<` as left-to-right mapping and `@`
  as pairing.
- Precedence matches intent, because it follows the composition flow.
- Enterprise predictability: one operator has one meaning, and the methods stay canonical for complex
  flows.
- The migration stays controlled: a breaking change touches operator aliases only, and the method
  APIs stay stable.

The sixth reason is symbol fit: `|` is reserved for the alternative, and `+`, `&` and the comparison
operators are avoided. The [appendix](dr-0022-operator-overloading/appendix.md) holds the
derivation.

Three rules guide a caller:

- Operators serve short and linear chains, and methods serve flows that mix many steps or need
  explicit behavior: `<<` maps a value, `>>` flat_maps to an effect-returning function, `|` selects
  a fallback and `@` builds a product.
- Keep a production chain short, at two or three steps, and switch to methods for auditability. Add
  parentheses when mixing operators.
- Do not assume commutativity for `@` or `|`.

## Alternatives Rejected

The record weighs lawfulness, precedence and operator semantics in Python.

| Option                                              | Assessment                                                                                 | Conclusion  |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------ | ----------- |
| Keep `\|` for map and leave Alternative method-only | Avoids a breaking change, but choice reads wrong and `\|` conflicts with unions and merges | Not adopted |
| Use `&` for Alternative                             | Precedence is higher, but the symbol suggests a commutative intersection                   | Not adopted |
| Use `>=` for flat_map                               | Comparison semantics and chaining ambiguity                                                | Not adopted |
| No operators                                        | Lower readability                                                                          | Not adopted |

The record gives three reasons against `&` and `+` for the alternative: `&` suggests an intersection
or a conjunction and is commonly assumed commutative; `+` strongly implies commutativity, which the
alternative does not satisfy; and `&` binds tighter than `|`, which groups a fallback too tightly in
a chain.

It gives three reasons against `|` for map: `|` reads as choice in Python and now matches the
alternative; `|` serves unions and merges in modern Python, so using it for map adds noise; and `<<`
for map keeps `|` aligned with or else.

For the comparison operator and for the option without operators the record gives the assessment in
the table and nothing more.

## Consequences and Boundary

The decision has three advantages:

- Readability: `|` expresses choice directly and `>>` expresses sequencing.
- Correctness: the operator mapping is lawful, one operator has one meaning, and the identities are
  explicit.
- Predictability: the precedence groups as intended, and the methods stay canonical.

It carries six risks:

| Risk                                       | Impact                              | Level  | Mitigation                                                          |
| ------------------------------------------ | ----------------------------------- | ------ | ------------------------------------------------------------------- |
| Breaking change, `\|` remapped, `<<` added | Migration cost                      | High   | A migration guide and deprecations in a separate migration document |
| Operator misuse                            | Reduced clarity                     | Medium | Document the operator mappings and prefer methods                   |
| Precedence surprises                       | Wrong grouping                      | Medium | Require parentheses, and recommend methods in complex chains        |
| Error type of the empty alternative        | A type mismatch in a strict checker | Medium | Constrain `E` to include `EmptyError`, or expose a union with it    |
| Symbol overload, `\|` against unions       | Semantic confusion                  | Low    | Keep the operator set minimal and document its scope                |
| Reassociation of `@`                       | Type confusion                      | Low    | Provide the zip method and optional tuple flattening helpers        |

The record sets three acceptance conditions for the implementation:

1. Operator dispatch and overhead meet the performance checks of CI.
2. Property tests validate the functor, monad, applicative and alternative laws.
3. Each operator mapping stays one to one with a method combinator.

The boundary of the record: it applies to the effect type of
[di-effect-core](../../packages/di-effect-core/README.md). Operators are thin aliases, and the method
API stays canonical and unchanged.

The selected algebra is implemented in part. Checked on 2026-11-15, the code has the four operators
and the left-biased choice. It has no empty alternative, so the identity element that the advantages
and the alternative laws name is not implemented.

The record sets no performance budget; the [benchmark guide](../guides/perf/benchmarks.md) owns the
performance targets.

## Evidence and Revisit

The code owns the operators:
[`runtime/effect.py`](../../packages/di-effect-core/src/di_effect_core/runtime/effect.py) defines
`__lshift__`, `__rshift__`, `__or__` and `__matmul__`, and each one returns the result of its method.
The methods are `map`, `flat_map`, `zip` and `alt` beside them.

The code stands against the decision as follows:

- A probe applied all four operators to a pure effect. Each returned the expected value, the
  precedence example grouped as the record states, and the functor identity, the monad left identity
  and the non-commutativity of `|` held.
- The unit tests in
  [`test_effect.py`](../../tests/unit/di_effect_core/test_effect.py) use the four operators and
  assert the value of each.
- The original record offered a `then` method only where the type provides one. The effect type
  provides none, so flat_map with an ignored value is the form in use.
- No combinator builds the empty alternative, and no file outside this record and its appendix
  names `EmptyError`. The choice is therefore left-biased and has no identity element in the code. The
  formulas with an empty value in the [appendix](dr-0022-operator-overloading/appendix.md) describe
  the intended algebra and not a kept function, and the risk row on the error type of the empty
  alternative stays open, because there is no identity to type.
- The optional magic methods of the [appendix](dr-0022-operator-overloading/appendix.md), a call, an
  item read and an await, do not exist on the effect type today. The effect type defines no boolean,
  length, iteration or containment method either, which matches the warning against implicit control
  flow.
- The performance condition is not checked. The original record said that no performance check
  existed yet, and no CI step and no Nox session names the operators today.

Related records: [DR-0002](dr-0002-effect-five-layer.md) for the layering,
[DR-0003](dr-0003-effect-standardization.md) for the core type set,
[DR-0021](dr-0021-config-dsl-syntax-sugar.md) for the configuration sugar and
[DR-0023](dr-0023-result-type-definition.md) for Result.

Revisit if a proposed operator changes the selected algebraic meaning, violates one of the six
selection constraints, or needs another overload beyond the minimal set; convenience alone is not a
trigger to expand the set.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P2. The record
changed as follows:

| Version | Date       | Class    | Change                                          |
| ------- | ---------- | -------- | ----------------------------------------------- |
| 7.1     | 2026-01-26 | Amended  | Centralize ADR budget targets in BENCHMARK_SPEC |
| 6.0     | 2026-01-23 | Accepted | Initial minimal operator set                    |
