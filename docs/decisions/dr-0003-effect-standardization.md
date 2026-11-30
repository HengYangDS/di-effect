---
subject: di-effect:decision:dr-0003
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/effect/core.py
    - ../../packages/di-effect-core/src/di_effect_core/computation/core.py
    - ../../packages/di-effect-core/src/di_effect_core/computation/io.py
    - ../../packages/di-effect-core/src/di_effect_core/computation/reader.py
    - ../../packages/di-effect-core/src/di_effect_core/computation/state.py
    - ../../packages/di-effect-core/src/di_effect_core/computation/writer.py
decision_id: DR-0003
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0003: Core Effect Type Standardization

## Context

Python ecosystems offer many effect variants, such as IO, State and Reader. A dependency-injection
kernel built on functional programming does not profit from carrying many of them as core types:
each one raises the learning cost and the maintenance burden. A standardized, minimal core type set
keeps the 1.x surface stable and leaves room for extension in 2.x or in user space.

The question is which effect types the 1.x core includes, and which it defers or externalizes.

Two invariants shape the answer:

- Minimality: the core type set is small enough to learn and to test.
- Semantic completeness: the core types cover dependency-injection composition, error handling and
  extension hooks.

The record also requires these properties:

- Common coverage: dependency injection, error handling and deferred computation.
- Simplicity: no type proliferation in the core.
- Evolution: additional types can arrive in 2.x without breaking core contracts.
- Dependency reuse: extensions reuse the packages that their manifests declare and add no core
  types.

It rests on three assumptions:

- Specialized composition preserves the Result and Effect semantics and the Computation policy
  boundary.
- Consumers run a type checker and profit from stable type shapes.
- The core owns IO, Reader, State and Writer; external helpers and domain effects stay extensions.
  [DR-0041](dr-0041-mece-package-ontology-and-extension-modes.md) is the record that rules on
  package ownership.

It sets two non-goals: no independent effect runtime and no higher-kinded encoding, and the core
does not check the functor and monad laws at run time.

The record refers to other owners for its constraints:

- Python 3.12 is the runtime floor, and the code also runs on 3.13 and 3.14. Each package manifest
  declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on
  the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)).
- Value objects are `attrs` classes with `attrs.frozen`, and no package imports `dataclasses`.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds that rule.
- Layer boundaries follow [DR-0002](dr-0002-effect-five-layer.md), type variables follow
  [DR-0009](dr-0009-type-variable-management.md), and Result follows
  [DR-0023](dr-0023-result-type-definition.md).
- Dependency ranges live in each package manifest and are pinned by `uv.lock`. Prefer the standard
  library and the admitted packages, and write no bespoke core abstraction.

## Decision

Result and Effect are the primitives. Computation binds a function's dependencies over them.
Specialized IO, Reader, State and Writer composition lives in the core, in four modules of
`di_effect_core.computation`. Package ownership is ruled by
[DR-0041](dr-0041-mece-package-ontology-and-extension-modes.md), which gives the computation
semantics to `di-effect-core`.

| Type          | Layer   | Role                                  |
| ------------- | ------- | ------------------------------------- |
| `Result`      | Layer 0 | Error as data and explicit boundaries |
| `Effect`      | Layer 1 | Pure functional composition           |
| `Computation` | Layer 2 | Dependency map of a function          |

Two properties of the mapping follow:

- Result and Effect are the primitives, and Computation carries the dependency map.
- The specialized computations have concrete owners: the modules `io`, `reader`, `state` and
  `writer` of `di_effect_core.computation`. This record once placed them in extensions only. Its
  amendment of 2026-10-09 withdrew that placement to follow the core ownership that
  [DR-0041](dr-0041-mece-package-ontology-and-extension-modes.md) rules, and it kept the Result and
  Effect primitives and the ban on a higher-kinded encoding.

Four rules guide a caller:

1. Error or value modeling uses `Result`.
2. Pure composition uses `Effect`.
3. A function whose dependencies are injected uses `Computation`.
4. IO, Reader, State and Writer use the corresponding core computation module, and domain effects
   stay user extensions.

The design derives from the invariants in two steps. Minimality limits the core to Result, Effect
and Computation. The evolution requirement keeps one runtime and folds specialized composition into
its owner. The
[appendix](dr-0003-effect-standardization/appendix.md) holds the boundary diagram.

The design keeps the core boundary visible: the core owns the primitives and their specialized
composition, domain effects stay external, and Computation remains the dependency binding rather
than a competing runtime.

## Alternatives Rejected

The record weighed two alternatives and adopted neither.

| Option                   | Assessment                      | Conclusion  |
| ------------------------ | ------------------------------- | ----------- |
| Full effect type catalog | High complexity and maintenance | Not adopted |
| User-only types          | No standard semantics for core  | Not adopted |

A full effect library brings broad expressiveness and a rich algebra, and it costs complexity, a
toolchain burden and more maintenance. The minimal core set was selected for clear semantics, a
lower cognitive cost and a stable API. Its constraint is that specialized composition must reuse the
core Result and Effect execution semantics.

For the user-only alternative the record gives the assessment in the table and nothing more.

## Consequences and Boundary

The decision has three advantages:

- Lower learning cost: a small and consistent type set.
- Maintainability: the test surface stays controlled.
- Clear evolution: additional types can be considered in 2.x without breaking 1.x.

It carries two risks:

| Risk                          | Impact                 | Level  | Mitigation                           |
| ----------------------------- | ---------------------- | ------ | ------------------------------------ |
| Advanced abstractions missing | Reduced expressiveness | Medium | Extension guidance and patterns      |
| Duplicate combinators         | Some reuse loss        | Low    | Protocol-based combinators on demand |

The boundary of the record: it defines the core type set of
[di-effect-core](../../packages/di-effect-core/README.md). Domain effects stay outside the core, and
no second runtime or higher-kinded encoding enters it.

The record sets no performance budget; the [benchmark guide](../guides/perf/benchmarks.md) owns the
performance targets.

## Evidence and Revisit

The code owns the type set:

- Layer 0 is [`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py),
  Layer 1 is
  [`effect/core.py`](../../packages/di-effect-core/src/di_effect_core/effect/core.py) and
  Layer 2 is
  [`computation/core.py`](../../packages/di-effect-core/src/di_effect_core/computation/core.py).
- The specialized computations are
  [`computation/io.py`](../../packages/di-effect-core/src/di_effect_core/computation/io.py),
  [`computation/reader.py`](../../packages/di-effect-core/src/di_effect_core/computation/reader.py),
  [`computation/state.py`](../../packages/di-effect-core/src/di_effect_core/computation/state.py)
  and
  [`computation/writer.py`](../../packages/di-effect-core/src/di_effect_core/computation/writer.py).

The code stands against the decision as follows:

- The three core types exist, and so do the four specialized computations. `Reader` holds a core
  `Effect`. `IO`, `State` and `Writer` hold a callable that returns a `Result`, and each of the four
  has a `to_effect` method that returns a core `Effect`. Of the package, the four modules import only
  the `result` modules and `effect/core.py`, so none brings a second runtime. A probe ran one of
  each and received a `Success`.
- `Computation` has no run method, so it does not execute. Its fields are the function, its effect,
  the map-backend selection and the dependency map; it has no metadata, policies or hooks.
- No package source names a higher-kinded encoding: a search of every package source tree for the
  words finds nothing. This matches the first non-goal.
- The laws are checked in tests, not at run time:
  [`test_computation_laws.py`](../../tests/unit/di_effect_core/test_computation_laws.py) runs
  functor and monad laws over the four specialized computations through the helpers in
  `di_effect_test.laws`.
- The type checker in use is `ty`, run by the Nox session `types` over every package source tree.
- The original appendix held two sketches. The first declared its own `Effect` and `Computation`
  classes with different fields, so it would replace the kept code rather than illustrate it. The
  second imported `toolz`. No package manifest declares `toolz`; `uv.lock` lists it as a requirement
  of three locked packages, `dask`, `distributed` and `partd`, and the import fails in the
  interpreter used for the probes. Both sketches were dropped.

Related records: [DR-0002](dr-0002-effect-five-layer.md) for the layering,
[DR-0009](dr-0009-type-variable-management.md) for type variables,
[DR-0017](dr-0017-hkt-simulation.md) for the rejected higher-kinded simulation,
[DR-0023](dr-0023-result-type-definition.md) for Result and
[DR-0027](dr-0027-hook-contracts.md) for hook contracts.

Revisit if a specialized computation can no longer compose over Result and Effect in the accepted
core owners without a second runtime or a higher-kinded simulation.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record
changed as follows:

| Version | Date       | Class    | Change                                                                                                                                         |
| ------- | ---------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| 2.5     | 2026-12-01 | Amended  | Computation binds dependencies only; no named helper libraries                                                                                 |
| 2.4     | 2026-10-09 | Amended  | Align specialized computation placement with the core ownership of DR-0041; preserve the Result and Effect primitives and the no-HKT semantics |
| 2.3     | 2026-02-28 | Amended  | Doc maintenance: update Result import paths                                                                                                    |
| 2.2     | 2026-01-26 | Amended  | Centralize ADR budget targets in BENCHMARK_SPEC                                                                                                |
| 1.0     | 2026-01-21 | Accepted | Initial core type set                                                                                                                          |
