---
subject: di-effect:decision:dr-0024
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/result/combinators.py
    - ../../packages/di-effect-core/src/di_effect_core/result/inspectors.py
decision_id: DR-0024
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-10-14
record_reviewed: 2026-11-15
---

# DR-0024: Optional Result Combinator Extensions

## Context

The Result core is deliberately minimal, which keeps the error boundaries explicit, the composition
predictable and the code auditable. Teams still need conveniences such as a value-or-default read or
a swap of the two branches, and some of them expect the style of returns. When these conveniences
enter the core, they widen the surface and raise the cognitive load of enterprise users. A separate
extension module admits the optional conveniences without weakening the core guarantees.

The question is how to offer optional Result conveniences while the core semantics, the explicit
boundaries and the low cognitive load stay intact.

Two invariants shape the answer:

- Semantic invariant: an extension is definable through the core Result algebra and introduces no
  constructor and no new semantics.
- Behavioral invariant: an extension introduces no implicit capture of an exception, no implicit
  truthiness and no loss of metadata.

The record also requires five properties:

- Explicit boundaries: an extension function is exact by default, and a safe variant stays explicit
  and scoped.
- No short alias: the extension surface has no ok or err, and no synonym overload.
- Optional import: the core namespace does not import an extension by default.
- Composability: an extension keeps short-circuit semantics and metadata propagation.
- No overlap: sequence and traverse stay in the Result core of
  [DR-0023](dr-0023-result-type-definition.md), and the extensions add derived conveniences only.

It rests on two assumptions: `Result` in
[`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py) owns the current
semantics, and [DR-0023](dr-0023-result-type-definition.md) keeps their rationale; and enterprise
review favors an explicit name over a short one.

It sets three non-goals: no returns-style alias, such as an alias for flat_map, for the alternative
or for lash; no generator-based do-notation, because it needs a plugin and adds control-flow
complexity; and no asynchronous Result in the core.

Other owners set the constraints:

- Python 3.12 is the runtime floor, and the code also runs on 3.13 and 3.14. Each package manifest
  declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on
  the three interpreters.
- Typing names come from the standard library, and runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)).
- Value objects are `attrs` classes with `attrs.frozen`, and no package imports `dataclasses`.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds that rule.
- Type variables follow [DR-0009](dr-0009-type-variable-management.md).
- Dependency ranges live in each package manifest and are pinned by `uv.lock`, and an older version
  may stay pinned while a newer one takes a compatible range.
- An extension stays dependency-free, and an optional adapter may reuse an existing helper library
  inside an extension only.

The record governs the non-core Result combinators and the optional conveniences. The core semantics
stay with [DR-0023](dr-0023-result-type-definition.md).

## Decision

The core provides opt-in Result combinator modules that hold explicit combinators only, with no
alias. Each invariant maps to one property of the design:

| Invariant             | How the design guarantees it            |
| --------------------- | --------------------------------------- |
| Semantic preservation | Extensions defined via core combinators |
| No implicit boundary  | No exception capture or truthiness      |
| Metadata consistency  | Extensions keep the metadata rules      |

The extensions are pure functions, and they live in `di_effect_core.result.combinators` and
`di_effect_core.result.inspectors`, which keeps the core namespace free.

The extension surface has five groups:

- Value extraction: `map_or` and `map_or_else`.
- Applicative helpers: `apply`, `zip` and `zip_with`.
- Structural helpers: `swap`, valid only when the success value is an exception.
- Validation helpers: `ensure`, which takes a predicate and an error factory and stays exact, with
  no capture.
- Inspection helpers: `inspect_success` and `inspect_failure`, which have side effects only, and an
  exception inside them propagates.

Three rules follow. An extension is an explicit import, with no short alias and no synonym overload.
Each helper is definable from the core combinators and catches no exception. The metadata follows
the core merge rules, and a helper over two results merges the tracing and audit metadata with the
right side winning.

The design derives from the invariants in three steps. The semantic invariant leaves the extensions
definable through the core combinators alone. The behavioral invariant forbids an implicit capture
and an implicit truthiness. Enterprise usability gives explicit names and no synonym overload.

The [appendix](dr-0024-result-extensions/appendix.md) holds the selection tree and the boundary
diagram. An extension is opt-in and does not widen the core semantics.

## Alternatives Rejected

The record weighed three options: two rejected in the table, and the separate extension module,
which was selected.

| Option                   | Assessment                           | Conclusion  |
| ------------------------ | ------------------------------------ | ----------- |
| All conveniences in core | Higher cognitive load, less explicit | Not adopted |
| returns-style aliases    | Adds synonyms, lowers readability    | Not adopted |

The record gives one reason in more detail for each side:

- Putting every convenience in the core gives one surface and fewer imports, but it raises the
  cognitive load and blurs the explicit boundary contract.
- Providing returns-style aliases eases a migration from returns, but it adds synonym overloads and
  reduces readability in enterprise review.

The separate extension module was selected because it keeps the core clear and still gives the
conveniences inside the relevant scope. It requires the caller to opt in and to learn a second
namespace.

## Consequences and Boundary

The decision has three advantages:

- Clarity: the core API stays minimal and explicit.
- Ergonomics: a team can opt in to a convenience without a drift of policy.
- Auditability: an explicit name avoids alias confusion in review.

It carries two risks:

| Risk                  | Impact                          | Level  | Mitigation                                   |
| --------------------- | ------------------------------- | ------ | -------------------------------------------- |
| Surface fragmentation | Inconsistent usage across teams | Medium | Document and recommend core-only defaults    |
| Extension drift       | New semantics creep in          | Medium | A record update is required for a new helper |

The boundary of the record: it defines the non-core Result combinators and the optional conveniences
of [di-effect-core](../../packages/di-effect-core/README.md), under the modules `result.combinators`
and `result.inspectors`.

It sets no performance budget of its own. Targets are centralized in the
[benchmark guide](../guides/perf/benchmarks.md), and that guide does not name this record.

## Evidence and Revisit

The code owns the extensions:

- [`result/combinators.py`](../../packages/di-effect-core/src/di_effect_core/result/combinators.py)
  holds `map_or`, `map_or_else`, `apply`, `zip`, `zip_with`, `swap` and `ensure`.
- [`result/inspectors.py`](../../packages/di-effect-core/src/di_effect_core/result/inspectors.py)
  holds `inspect_success` and `inspect_failure`.
- `result/base.py` keeps `sequence` and `traverse`, as the no-overlap rule states.

The code stands against the decision as follows:

- Every named helper exists with the stated surface. `ensure` takes the result, a predicate and an
  error factory, and `swap` constrains its error type to an exception, which matches its note that
  it applies only to an exception-valued success.
- No helper captures an exception. Each one reads the branch and returns a result, so an exception
  raised inside a passed function escapes to the caller.
- The core namespace imports no extension by default. The package init modules hold no code, so a
  caller imports a helper by name from its module.
- The helpers merge the tracing and audit metadata with the right side winning, through one internal
  merge helper.
- The original appendix carried two long Python prototypes. They were an earlier form of the kept
  module: the current bodies add casts and an `_as_metadata` step, and the internal merge helper
  takes four maps where the prototype took two Results. The code owns the current bodies, so the
  prototypes were dropped and the record names the modules instead.

Related records: [DR-0023](dr-0023-result-type-definition.md) for the Result core and
[DR-0009](dr-0009-type-variable-management.md) for type variables.

Revisit if a proposed Result helper duplicates an existing combinator, captures an exception
implicitly, or changes the opt-in boundary of the extensions.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P2. The record changed
as follows:

| Version | Date       | Class    | Change                                                     |
| ------- | ---------- | -------- | ---------------------------------------------------------- |
| 1.6     | 2026-10-14 | Amended  | Align the Result behavior authority with the Result source |
| 1.5     | 2026-02-28 | Amended  | Doc maintenance: update Result import paths                |
| 1.4     | 2026-01-26 | Amended  | Promote to accepted                                        |
| 1.3     | 2026-01-26 | Amended  | Tighten the swap type constraint and the prototype notes   |
| 1.0     | 2026-01-24 | Accepted | Initial result extensions scope                            |
