---
subject: di-effect:decision:dr-0017
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/effect/core.py
decision_id: DR-0017
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-10-09
record_reviewed: 2026-12-01
---

# DR-0017: Higher-Kinded Types Simulation

## Context

Higher-kinded types unify the Functor and Monad abstractions across core types, and they would
remove some duplication between combinators. Python has no native higher-kinded types, and the usual
simulations lean on complex typing tricks or on type-checker plugins. For a long-lived enterprise
code base, toolchain compatibility and readability outweigh theoretical completeness.

The question is whether the core should introduce a higher-kinded simulation to unify its type
abstractions while keeping the toolchain usable.

Three invariants shape the answer:

- Toolchain compatibility: the code works with the standard type checkers, with no plugin.
- Readability: a new contributor can read the core type signatures.
- Zero overhead: no runtime wrapper and no dynamic dispatch.

The record also requires four properties:

- Cross-type reuse wherever it is feasible.
- Type variables that follow [DR-0009](dr-0009-type-variable-management.md).
- Lawfulness of Result and Effect ([DR-0023](dr-0023-result-type-definition.md),
  [DR-0002](dr-0002-effect-five-layer.md)).
- Reuse through Protocols instead of new abstract base classes.

It rests on three assumptions:

- Production toolchains have no type-checker plugins.
- Protocol-based reuse covers most of the shared behavior.
- Readers of the API value clarity over type-level expressiveness.

It sets four non-goals: no kind encoding or type-level emulation in the core, no runtime typeclass
registry, no run-time enforcement of the functor and monad laws, and no independent runtime for the
core IO, Reader, State and Writer types, which reuse Result and Effect instead of higher-kinded
dispatch.

The record refers to other owners for its constraints:

- Python 3.12 is the runtime floor, and the code also runs on 3.13 and 3.14. Each package manifest
  declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on
  the three interpreters.
- Typing names come from the standard library, and no type-checker plugin is used. Runtime backport
  wrappers are retired ([DR-0008](dr-0008-backports-integration.md)).
- Type variables follow [DR-0009](dr-0009-type-variable-management.md), and
  [DR-0003](dr-0003-effect-standardization.md) governs the primitive semantics. The specialized
  computations IO, Reader, State and Writer live in the core, in `di_effect_core.computation`.
  [DR-0041](dr-0041-mece-package-ontology-and-extension-modes.md) is the record that rules on
  package ownership.
- Typing dependencies stay inside the standard library. Dependency ranges live in each package
  manifest and are pinned by `uv.lock`, and admitted packages are preferred over a bespoke
  framework.

## Decision

The core does not implement a higher-kinded simulation. The record refuses that proposal and uses
first-order generics with type-specific Protocols where a scope needs them. This matches
[DR-0003](dr-0003-effect-standardization.md): the specialized core computations compose over Result
and Effect without simulating higher kinds and without a second runtime.

Each invariant maps to one property of the design:

| Invariant               | How the design guarantees it   |
| ----------------------- | ------------------------------ |
| Toolchain compatibility | No kind encoding and no plugin |
| Readability             | Simple generics and Protocols  |
| Zero overhead           | No runtime abstraction layer   |

Three rules guide a caller:

- Use the concrete type methods first.
- When a reuse appears in three or more places, introduce a type-specific Protocol.
- When cross-type reuse still lacks an answer, record it for evaluation in 2.x.

The design derives from the invariants in two steps. Toolchain compatibility forbids a higher-kinded
simulation in the core. The rule of three restricts shared behavior to Protocols. The
[appendix](dr-0017-hkt-simulation/appendix.md) holds the boundary diagram and the Protocol sketch.

The core does not depend on a higher-kinded abstraction that a user defines. Its specialized
computations stay concrete first-order types, and domain abstractions stay in extensions.

## Alternatives Rejected

The record weighed three alternatives and adopted none.

| Option                | Assessment                   | Conclusion  |
| --------------------- | ---------------------------- | ----------- |
| HKT via Kind encoding | Complex and checker-specific | Not adopted |
| Mypy plugins          | Tooling lock-in              | Not adopted |
| Documentation only    | Insufficient for reuse       | Not adopted |

A higher-kinded simulation brings theoretical uniformity across the core types, and it costs complex
typing, lower readability and dependence on a plugin. First-order generics with Protocols were
selected for their standard tooling support and maintainable signatures. Their constraint is some
duplication between combinators.

For the mypy-plugin alternative and the documentation-only alternative the record gives the
assessment in the table and nothing more.

## Consequences and Boundary

The decision has two advantages:

- Toolchain stability: it works with the standard checkers.
- Maintainability: simpler signatures make onboarding easier.

It carries one risk:

| Risk                      | Impact                      | Level  | Mitigation                           |
| ------------------------- | --------------------------- | ------ | ------------------------------------ |
| Reduced abstraction reuse | More combinator duplication | Medium | The rule of three and Protocol reuse |

The boundary of the record: the core composition uses the first-order Result and Effect and the
specialized computations IO, Reader, State and Writer, which live in the core as four modules of
`di_effect_core.computation`. It admits no higher-kinded simulation and no encoding tied to one type
checker. Core APIs use first-order generics and type-specific Protocols only, and a user-defined
higher-kinded abstraction stays outside the core.

The record sets no performance budget; the [benchmark guide](../guides/perf/benchmarks.md) owns the
performance targets.

## Evidence and Revisit

The type-variable and alias declarations were in `types.py`, which 0.5.0 removes; the first-order
types are in [`effect/core.py`](../../packages/di-effect-core/src/di_effect_core/effect/core.py) and
[`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py). The type
checker is `ty`, configured in [`.config/checks/ty/ty.toml`](../../.config/checks/ty/ty.toml) and
run by the Nox session `types`.

The code stands against the decision as follows:

- The core type parameters are first order. `Effect` declares `R`, `E` and `T`, and `Result`
  declares `E` and `T`; neither carries a kind parameter.
- No package source names a higher-kinded encoding: a search of every package source tree for the
  words finds nothing. A walk of the core package lists 208 modules and subpackages. One name holds
  the word kind, `di_effect_core.markers.kinds`, and that module holds six marker constants such as
  `KIND_INJECT`, not a kind encoding.
- [`ty.toml`](../../.config/checks/ty/ty.toml) sets the Python version and an empty list of extra
  paths, and names no plugin. The tree has no mypy configuration.
- Protocols are the reuse tool in place. The core package declares them for the persistent set, the
  spec compiler and plan runner, the event bus, the injector context, the async injector context and
  the optional dependency, among others.
- The specialized computations live in
  [`computation/io.py`](../../packages/di-effect-core/src/di_effect_core/computation/io.py),
  [`computation/reader.py`](../../packages/di-effect-core/src/di_effect_core/computation/reader.py),
  [`computation/state.py`](../../packages/di-effect-core/src/di_effect_core/computation/state.py)
  and
  [`computation/writer.py`](../../packages/di-effect-core/src/di_effect_core/computation/writer.py).
  Each is a first-order generic class.
- The original record cited two guideline pages under `rules/guidelines/decision` for the Protocol
  rule and the typing conventions. Both pages left the tree on 2026-11-15, and
  [CONTRIBUTING.md](../../CONTRIBUTING.md) states neither convention. This record states the
  Protocol rule itself and links no page for it.
- The Protocol sketch of the original appendix runs against the standard library alone and is kept
  in the appendix as an illustration.
- The functor and monad laws are checked in tests over the specialized computations
  ([`test_computation_laws.py`](../../tests/unit/di_effect_core/test_computation_laws.py)), not at
  run time.

Related records: [DR-0002](dr-0002-effect-five-layer.md) for the layering,
[DR-0003](dr-0003-effect-standardization.md) for the core type set,
[DR-0009](dr-0009-type-variable-management.md) for type variables and
[DR-0023](dr-0023-result-type-definition.md) for Result.

The record keeps three evaluation triggers for 2.x, and the revisit condition rests on them:

- The standard type checkers support an equivalent of higher-kinded types without a plugin.
- At least two cross-type use cases cannot be expressed through Protocols.
- The change adds no runtime overhead and does not lower readability.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P2. The record changed
as follows:

| Version | Date       | Class   | Change                                                                                                                                         |
| ------- | ---------- | ------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.5     | 2026-12-01 | Amended | Drop the claim that the removed guideline pages are tracked                                                                                    |
| 1.4     | 2026-10-09 | Amended | Align specialized computation placement with the core ownership of DR-0041; preserve the Result and Effect primitives and the no-HKT semantics |
| 1.3     | 2026-01-26 | Amended | Centralize ADR budget targets in BENCHMARK_SPEC                                                                                                |
| 1.0     | 2026-01-21 | Amended | Reject HKT simulation                                                                                                                          |
