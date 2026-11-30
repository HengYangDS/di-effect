---
subject: di-effect:decision:dr-0031
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/registry/core.py
    - ../../packages/di-effect-core/src/di_effect_core/registry/registration.py
decision_id: DR-0031
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0031: No-Facade Field Capability Absorption

## Context

Prior designs used a Field metaphor to group registrations and observations. The current core
already provides `Registry`, `DependencyGraph` and `Injector` as the authoritative runtime, so a
facade duplicates semantics and breaks the SSOT and MECE rules: one source of truth, and parts that
are mutually exclusive and collectively exhaustive.

The aim is to keep the functionality while removing redundant runtime surfaces. A breaking change is
accepted for clarity, testability and long-term maintainability.

The question is how the core preserves the Field capabilities while removing the facade and keeping
one explicit runtime surface. Three invariants bound the answer:

- Single runtime surface: the core exposes one set of runtime contracts.
- Explicit identity: name keys and type keys are explicit
  ([DR-0030](dr-0030-dependency-key-policy.md)).
- Determinism: graph operations and resolution stay deterministic.

The core has to keep these capabilities:

- Name-based dependency identity through `NameKey` and `Path`.
- Explicit aliasing between name keys and type keys, with no implicit conversion.
- Graph edge operations, explicit on `DependencyGraph`.
- Hook events and diagnostics for resolution by name.
- Convenience helpers as thin functions without new runtime types.

Two assumptions shape the scope. Breaking changes are accepted to remove redundancy, and any prior
naming or DSL wrappers can live outside the core as optional extensions.

Three non-goals follow: no Field facade or metaphor layer in the core, no parallel runtime or cache
semantics distinct from the core, and no compatibility shims inside the core.

Other owners set the constraints, and this record refers to them without restating them:

- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- DepKey identity: code uses the DepKey wrappers
  ([DR-0030](dr-0030-dependency-key-policy.md)).
- Error policy: a framework failure is an exception and a business failure is a Result
  ([DR-0028](dr-0028-error-channel-policy.md), [DR-0023](dr-0023-result-type-definition.md)).
- Hook contracts: the same hook taxonomy and payloads apply
  ([DR-0027](dr-0027-hook-contracts.md)).
- Graph semantics:
  [`DependencyGraph`](../../packages/di-effect-core/src/di_effect_core/graph/core.py) is
  authoritative ([DR-0018](dr-0018-graph-persistence.md)).
- Immutability: core data structures stay immutable ([DR-0001](dr-0001-immutability.md)).
- Project standard: simple value objects use
  [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- Dependency reuse: prefer packages from the package manifest, and add no facade framework.
- Dependency versions: the package manifest owns the dependency ranges.
- Compatibility and dependency policy are referenced here, not duplicated.

## Decision

The Field facade leaves the core, and its capabilities are absorbed directly into the core
contracts: [`Registry`](../../packages/di-effect-core/src/di_effect_core/registry/core.py),
[`DependencyGraph`](../../packages/di-effect-core/src/di_effect_core/graph/core.py),
[`Injector`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py) and
[`DepKey`](../../packages/di-effect-core/src/di_effect_core/keys/core.py).

Each invariant has one guarantee:

| Invariant              | How the design guarantees it                                                                                         |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------- |
| Single runtime surface | No facade layer; only the core contracts                                                                             |
| Explicit identity      | `NameKey` and `TypeKey` only; a bare type is shorthand for a `TypeKey` ([DR-0030](dr-0030-dependency-key-policy.md)) |
| Determinism            | Graph operations stay pure and ordered                                                                               |

Each Field capability maps to one core contract:

| Prior capability        | Core contract                                                                                            | Notes                            |
| ----------------------- | -------------------------------------------------------------------------------------------------------- | -------------------------------- |
| Named keys              | [`NameKey`](../../packages/di-effect-core/src/di_effect_core/keys/core.py) and `Path`                    | Canonical dot-separated identity |
| Particles               | [`Registry`](../../packages/di-effect-core/src/di_effect_core/registry/core.py) registrations            | No wrapper type in the core      |
| entangle                | [`DependencyGraph`](../../packages/di-effect-core/src/di_effect_core/graph/core.py) edges                | Explicit graph operations        |
| observe and observe_all | [`Injector`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py) resolve and run | Direct calls, no facade          |

Three rules follow:

- No new runtime type emulates Field.
- Any prior naming convenience belongs in an extension, not in the core.
- A named key emits the same resolve events as a typed key; registrations and graph operations
  emit none, since [DR-0027](dr-0027-hook-contracts.md) defines no such event.

Keeping the facade has one strength, familiar ergonomics for prior usage. It duplicates the
runtime surface and breaks the SSOT and MECE rules. Absorption won on a single authoritative API,
clearer semantics and lower maintenance cost, at the price of a breaking change for Field users
and the migration guidance it requires.

Four rules guide the code that uses the core:

- Use `Registry`, `DependencyGraph` and `Injector` directly.
- Use `NameKey` and `Path` for named dependencies, and `TypeKey` for type-based injection.
- Use explicit alias mappings when bridging key kinds.
- Provide any prior naming as an optional extension, never in the core.

Each invariant leads to one part of the design. The single runtime surface removes the facade
layer, explicit identity admits only the DepKey wrappers, and determinism gives explicit graph APIs
with ordered operations.

The core exposes one runtime surface, and any prior naming is extension-only. The
[appendix](dr-0031-field-capability-absorption/appendix.md) holds the boundary diagram and the
migration mapping from each prior name to its core replacement.

## Alternatives Rejected

The record weighed two other options and adopted neither:

| Option             | Assessment                       | Conclusion  |
| ------------------ | -------------------------------- | ----------- |
| Keep facade        | Duplicate semantics and surfaces | Not adopted |
| Full Field runtime | Parallel system and drift        | Not adopted |

The assessment column is the whole reason the record gives for each.

## Consequences and Boundary

The decision has three advantages:

- Clarity: one runtime surface and one source of truth for injection semantics.
- Testability: fewer layers and indirections in hot paths.
- Maintainability: less duplication and less drift.

It carries two risks:

| Risk            | Impact                   | Level  | Mitigation                                      |
| --------------- | ------------------------ | ------ | ----------------------------------------------- |
| Breaking change | Prior Field usage breaks | High   | Migration guide and optional extension adapters |
| User confusion  | Transition period        | Medium | Clear docs and updated examples                 |

The boundary of the record:

- It removes the Field facade from the core and absorbs its capabilities into core contracts
  only. It introduces no new runtime layer.
- It applies to [di-effect-core](../../packages/di-effect-core/README.md), to the core surface.
- A Field facade or metaphor layer, a parallel runtime or cache semantics distinct from the core,
  and compatibility shims inside the core are out of scope.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

## Evidence and Revisit

The code owns the surfaces: `Registry` in
[`registry/core.py`](../../packages/di-effect-core/src/di_effect_core/registry/core.py),
`Registration` in
[`registry/registration.py`](../../packages/di-effect-core/src/di_effect_core/registry/registration.py),
`DependencyGraph` in
[`graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py), `Injector` in
[`injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)
and the key types and the `Path` alias in
[`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py).

Checked on 2026-11-15, these parts of the decision hold in the code:

- The operations of the mapping exist: `Registry.register` and `Registry.alias`,
  `DependencyGraph.add_edge`, and `Injector.register`, `Injector.alias`, `Injector.resolve` and
  `Injector.run`. The injector also has an edge operation of its own, `Injector.add_dependency`,
  and `Injector.resolve_all`.
- No tracked file declares a class named `Field` or `Particle`, or a function named `entangle` or
  `observe_all`. A search of the package sources for those names as words prints no line; the same
  search for `Registry` prints 17 files.
- `Registry` takes explicit keys only. `ensure_dep_key` in
  [`keys/normalize.py`](../../packages/di-effect-core/src/di_effect_core/keys/normalize.py) returns
  a `TypeKey` or a `NameKey` unchanged and raises `TypeError` for anything else. A probe passed a
  bare class to `Registry.register` and to `Registry.alias`, and both raised `TypeError`. An alias
  from a `NameKey` to a `TypeKey` resolved through `Registry.resolve_alias`.
- `Registration` is an `attrs.frozen` record of a factory, a scope and a version, and it carries
  no wrapper type for a particle.
- `Path` is an alias of `tuple[str, ...]` in `keys/core.py`. Name identity is the dot-separated
  canonical string of `NameKey`.
- Read on 2026-12-01: the core holds no facade type; `DiContext` and `di.use` left in 0.5.0, and
  [`test_di_facade.py`](../../tests/unit/di_effect_core/test_di_facade.py) checks that
  `DiContext` is gone. The injector takes `DepKeyInput`, and `normalize_dep_key` in
  `keys/normalize.py` turns a bare class into a `TypeKey`. `registry/core.py` and `graph/core.py`
  call no hook.

The original cited the package file `graph/__init__.py` as the owner of the graph semantics. That
file is empty, so the citation now names `graph/core.py`, the module that defines
`DependencyGraph`. The original appendix carried a migration mapping of five rows with two notes.
It moved to the [appendix](dr-0031-field-capability-absorption/appendix.md) verbatim, beside the
boundary diagram.

Related records: [DR-0001](dr-0001-immutability.md) for immutability,
[DR-0018](dr-0018-graph-persistence.md) for the graph export,
[DR-0020](dr-0020-enterprise-architecture.md) for the ecosystem layout,
[DR-0023](dr-0023-result-type-definition.md) for the Result type,
[DR-0027](dr-0027-hook-contracts.md) for hook contracts,
[DR-0028](dr-0028-error-channel-policy.md) for the error channel and
[DR-0030](dr-0030-dependency-key-policy.md) for dependency keys.

Revisit if a live capability cannot be absorbed by Registry, DependencyGraph, Injector and DepKey
without introducing another Field-like core facade.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class      | Change                                                                                  |
| ------- | ---------- | ---------- | --------------------------------------------------------------------------------------- |
| 2.1     | 2026-12-01 | Amended    | No facade without exception; a bare type is a `TypeKey`; named keys emit resolve events |
| 2.0     | 2026-01-26 | Amended    | Absorb capabilities and remove facade                                                   |
| 1.0     | 2026-01-26 | Superseded | Field facade integration (superseded)                                                   |
