---
subject: di-effect:decision:dr-0001
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/registry/core.py
    - ../../packages/di-effect-core/src/di_effect_core/registry/versions.py
    - ../../packages/di-effect-core/src/di_effect_core/graph/core.py
    - ../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
decision_id: DR-0001
decision_status: accepted
owner: architecture-committee
date: 2026-01-23
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0001: Core Data Structure Immutability

## Context

di-effect-core manages the registry, the dependency graph, the execution plan and the Scope
lifecycle. Its data structures must satisfy version semantics, concurrent reads and cache-key
stability, while supporting long-term evolution over ten years and canary and hot updates in
enterprise settings.

Immutable structures provide structural sharing, traceability and concurrency safety, so they are a
reasonable core foundation.

The record states a boundary: it constrains immutability to the core data structures of
[di-effect-core](../../packages/di-effect-core/README.md). Business code and plugins are out of
scope, and Scope is a runtime-store exception to the rule.

The core question is how the framework core should choose data structures that meet its performance
targets while supporting version management, concurrency safety and deep immutability.

Five invariants follow from first principles:

- Version semantics: an update returns a new version within the immutable boundary, and an old
  version stays safe to roll back within a retention window. Scope is the runtime-store exception.
- Retention policy: a versioned structure exposes explicit release and a bounded retention, so
  memory cannot grow without limit.
- Deep immutability: core structures are recursively immutable, with structural sharing inside the
  defined boundary.
- Hashability: execution-plan dependency lists are canonical tokens, hashable and deterministically
  ordered, and the compiler normalizes unordered inputs for stable cache keys across backends and
  Python versions.
- Thread safety: reads are lock-free and writes are controlled.

The functional requirements are these:

- Core hot-path maps use MapBackend. Selection and diagnostics are defined in
  [DR-0029](dr-0029-mapbackend-strategy.md).
- Scope supports concurrent reads and on-demand writes by copy-on-write.
- The version lifecycle defaults to a retention window of current plus previous, offers a
  configurable generation bound and time limit, releases explicitly on a version swap, and binds
  Scope to a version.
- The execution-plan compiler canonicalizes unordered inputs, maps and sets, into stable ordered
  tokens for cache keys.

Two assumptions hold: core structures live in memory inside one process, and cross-process sharing
is out of scope; map keys are hashable, as types or tokens, so hashing stays stable.

Two things are non-goals: user data structures are not forced to be immutable, and C extensions are
not mandatory, because the fast path is optional.

The record also sets no performance budget of its own. Targets are centralized in the
[benchmark guide](../guides/perf/benchmarks.md) and apply per backend, and the record says that the
targets are absolute per backend and that continuous integration gates each backend independently.

The constraints are these:

- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. Every package
  manifest declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the
  tests on the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired, and a future
  typing backport needs a new governed Python portability contract
  ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use `attrs.frozen`, never dataclasses. Slots are disabled for a Generic class
  only where the runtime cannot combine slots with Generic. The compatibility wrapper that once made
  that choice is gone, and each class states its own slots setting.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the convention.
- Immutability rests on `attrs.frozen` and tuples for value objects, and `pyrsistent` is used where
  structural sharing matters, as in the graph. MapBackend selection is defined in
  [DR-0029](dr-0029-mapbackend-strategy.md).
- Mature packages are preferred over bespoke frameworks, and the package manifest owns the
  dependency ranges. The versions live there and are only referenced here.

## Decision

The selected approach is `MapBackend` for hot-path maps, `pyrsistent` for the graph structure, and
`attrs.frozen` with tuples for immutable value objects such as ExecutionPlan, Computation and
Registration.

The design guarantees each invariant as follows:

| Invariant         | How the design guarantees it                                                          |
| ----------------- | ------------------------------------------------------------------------------------- |
| Version semantics | Persistent MapBackend plus explicit version counters in mutable shells                |
| Retention policy  | Bounded retention of current plus previous, explicit release, Scope binding           |
| Deep immutability | `attrs.frozen` and tuples for value objects, `pyrsistent` for the graph               |
| Hashability       | Canonical tokens in the plan and compiler normalization of unordered input            |
| Thread safety     | Lock-free reads; writes locked in the variants of [DR-0012](dr-0012-thread-safety.md) |

Each core component maps to one structure:

| Component       | Data structure                                   | Reason                                      |
| --------------- | ------------------------------------------------ | ------------------------------------------- |
| Registry        | Mutable shell plus `MapBackend`                  | Version semantics and hot-path performance  |
| DependencyGraph | `attrs.frozen` plus `map_backend`, `pset`        | Graph structure and structural sharing      |
| ExecutionPlan   | `attrs.frozen` plus tuple                        | Stable cache key and ordered access         |
| Registration    | `attrs.frozen`                                   | Immutable record with minimal overhead      |
| Computation     | `attrs.frozen` plus tuple and `MapBackend`       | Immutable description and hot-path metadata |
| Scope           | Mutable shell plus `MapBackend`; frozen contexts | Copy-on-write with concurrent reads         |
| Config          | `attrs.frozen`                                   | Simple value object in a uniform style      |
| Result          | See [DR-0023](dr-0023-result-type-definition.md) | Result semantics have their own owner       |

Scope is a runtime store, so its references are the exception and are mutable. The scope manager
holds the singletons in a `MapBackend` whose reference a write replaces, under the caller's lock; it
does not mutate a shared map. A request or session holds a `ScopeContext`, which is frozen: a write
returns a new context, which the caller puts back into its context variable or session binding, and
a reader keeps the context that it read. Scope is version-bound, so switching registry versions
requires a new Scope or an explicit reset, which keeps mixed-version instances away.

The execution-plan compiler canonicalizes unordered inputs into stable ordered tokens, so no code
depends on iteration order. MapBackend remains a core abstraction with a minimal interface, and its
selection, semantics and diagnostics stay centralized in [DR-0029](dr-0029-mapbackend-strategy.md).

The selection rule for a new component is a short chain. A runtime store takes `MapBackend` with a
lock, preferring the fast path and falling back on failure. A profiled hot-path map takes
`MapBackend` the same way. A structure that needs deep immutability takes `pyrsistent`. A small
value object takes `attrs.frozen`. The reasoning behind each backend is in
[DR-0029](dr-0029-mapbackend-strategy.md); the graph keeps `pyrsistent` for structural sharing,
whose map and set types are expressive, pure Python and portable, at the cost of being slower on hot
paths than `immutables`.

`attrs.frozen` carries the shallow end: it is enough for a few fields without nested collections, it
keeps the project on a single value-object model, and it avoids a second value-object stack beside
`attrs`. A nested collection inside a value object is persistent or frozen. A class that relies on
`cached_property` needs a `__dict__`, so slots-only classes are avoided there.

## Alternatives Rejected

The record weighs four alternatives:

| Option          | Assessment                                                          | Outcome                                |
| --------------- | ------------------------------------------------------------------- | -------------------------------------- |
| dataclasses     | Fewer validators and converters, weaker frozen and slots ergonomics | Not adopted                            |
| Pure pyrsistent | Clear abstraction but slower on hot paths                           | Used only off the hot path             |
| Pure immutables | Fast but with a low-level API                                       | Unsuitable for complex object modeling |
| Custom stores   | Controllable but expensive to maintain                              | Not recommended                        |

The record gives the reason for each: one value-object model, a performance boundary, an API level,
and maintenance cost. A single backend design and a dual-path design are compared in
[DR-0029](dr-0029-mapbackend-strategy.md), which owns that choice.

## Consequences and Boundary

The decision has four advantages:

- Version management: multiple versions coexist and a rollback stays safe for a canary release.
- Concurrency safety: reads are lock-free and writes copy on write; the locked variants of
  [DR-0012](dr-0012-thread-safety.md) serialize them.
- Cache consistency: deep immutability gives stable cache keys.
- Extension boundary: Effect isolation keeps the business layer flexible.

The performance conclusion refers to [DR-0029](dr-0029-mapbackend-strategy.md) for the MapBackend
micro performance evidence, while system-level targets are the ones above and are validated at the
implementation stage.

It carries five risks:

| Risk                     | Impact                              | Level  | Mitigation                                             |
| ------------------------ | ----------------------------------- | ------ | ------------------------------------------------------ |
| Unbounded retention      | Memory growth or rollback ambiguity | High   | Retention window, explicit release, Scope binding      |
| Cache key nondeterminism | Cache misses or inconsistent plans  | Medium | Canonicalization rules and property tests              |
| Scope version mixing     | Cross-version instance leakage      | Medium | Scope binding, reset rules and tests                   |
| Learning curve           | Higher onboarding cost              | Medium | Documentation and public API wrappers                  |
| Version drift            | Inconsistent dependencies           | Medium | Dependency locks and the continuous-integration matrix |

The record sets acceptance conditions for the implementation stage:

1. Installation verification covers the active Python 3.12, 3.13 and 3.14 lanes, with dependency
   ranges constrained by the package manifests. The record named the editable core install as the
   check, by its identifier ENV-12 in the runbook registry of the time; that page is a
   [command reference](../guides/reference/runbook-registry.md) without identifiers since
   2026-11-15.
1. A version retention test shows at most one retained version after 100 generations and releasing
   all scopes, and the default window of current plus previous is enforced.
1. A Scope version binding test shows that a Scope does not mix instances across registry versions
   and that switching versions requires a new Scope or an explicit reset.
1. A deterministic plan normalization test shows the same dependency token order for the same
   logical plan across backends and Python versions.
1. MapBackend selection, parity and diagnostics meet the criteria of
   [DR-0029](dr-0029-mapbackend-strategy.md).

The boundary of the record:

- Effect is the only boundary between the core and the user layer. The framework composes Effects
  without reaching into Effect internals or business data structures, and the user layer stays
  unconstrained.
- MapBackend selection, semantics and diagnostics belong to
  [DR-0029](dr-0029-mapbackend-strategy.md). This record holds immutability semantics and version
  retention only.
- The selected approach gives clear failure boundaries and a simple object model. It costs
  discipline in return: a component must be placed on the right structure, and a nested collection
  must be persistent or frozen.

## Evidence and Revisit

The code owns the structures and the retention bound. `Registry` in
[`registry/core.py`](../../packages/di-effect-core/src/di_effect_core/registry/core.py) is the
mutable shell: it holds one `RegistryVersion` snapshot, publishes a new one on each write, and
prunes the bounded window. `RegistryVersion` and `RetentionPolicy` in
[`registry/versions.py`](../../packages/di-effect-core/src/di_effect_core/registry/versions.py) are
`attrs.frozen`; `RetentionPolicy` defaults to two generations and no time limit, and rejects a bound
of the wrong type with `TypeError` and a non-positive one with `ValueError`. `DependencyGraph` in
[`graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py) is `attrs.frozen`
over a persistent set and `MapBackend`, and `ExecutionPlan`, `Registration` and `Computation` are
`attrs.frozen`. `ScopeManager` in
[`scope/manager.py`](../../packages/di-effect-core/src/di_effect_core/scope/manager.py) replaces its
singleton map on each write, and `ScopeContext` in
[`scope/context.py`](../../packages/di-effect-core/src/di_effect_core/scope/context.py) is frozen
and returns a new context on `set`. The map abstraction is
[`runtime/maps/backend.py`](../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py).

Checked on 2026-11-15, the code stands against the decision as follows:

- A probe over the registry shows the retention window: after 100 generations, `retained_versions`
  holds two entries, the current and the previous; `release_version()` leaves one.
- No module under `packages` imports `dataclasses`: a tracked-tree search finds nothing there. The
  same search over `packages` for the three spellings of the frozen decorator, the attribute form,
  the bare decorator and the import form, finds 146 files: 43 hold the string `attrs.frozen` and 103
  hold the import line, and the two sets do not overlap.
- The map keys of the registry are `DepKey` values, which are `attrs.frozen` wrappers around a type
  or a canonical dotted name, so they hash and compare by value.
- `Computation` is frozen with `slots=False`, because it declares type parameters on the class;
  `Result[E, T]` and `MapBackendSelection[KMap, V]` keep slots. No value-object wrapper exists: a
  tracked-tree search for a `frozen` or `define` factory, a slots guard or a slots support check
  finds nothing, and every module that freezes a class imports `attrs` itself.
- The scope's write lock is supplied by the caller, as [DR-0012](dr-0012-thread-safety.md) rules:
  `ThreadSafeInjector` passes an `RLock` and `AsyncInjector` an `asyncio.Lock`, and a plain
  `Injector` passes none.

The record's original appendix carried prototype classes: a `Registry` with a `bindings` field and a
`version` counter, an `ExecutionPlan.is_valid` that took two integers, a `Scope` with a lock and a
`map_backend()`-built store, a `DependencyGraph` with `pset` and `map_backend` field factories, a
`Registration` and `Computation` pair, a `RetentionPolicy` sketch, and a `Config` value object. The
record also stated dependency minimums of `attrs` 22.2.0 and `pyrsistent` 0.18, which the manifest
has moved past. None matches the kept code (the registry keeps one versioned snapshot;
`ExecutionPlan.is_valid` takes a registry or a registry version; the scope context is frozen; the
retention bound lives in `registry/versions.py`; the similar value objects are `ResourceLimits` and
`DIConfig` in `injector/config.py`). The prototypes were illustrative, so they were dropped; the
selection and boundary diagrams and the retention notes moved to the
[appendix](dr-0001-immutability/appendix.md).

Related records: [DR-0012](dr-0012-thread-safety.md) for the thread-safety strategy,
[DR-0013](dr-0013-progressive-compilation.md) for progressive compilation,
[DR-0016](dr-0016-global-cache.md) for the global cache,
[DR-0023](dr-0023-result-type-definition.md) for the Result type,
[DR-0029](dr-0029-mapbackend-strategy.md) for the MapBackend strategy and
[DR-0032](dr-0032-python-portability-boundary.md) for the Python portability boundary. External
references: immutables, pyrsistent, attrs, persistent data structures and the hash array mapped
trie.

Revisit if a registry or Scope mutation changes an already-bound view, or if normalized unordered
dependencies produce different execution-plan keys across supported backends.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class     | Change                                                                     |
| ------- | ---------- | --------- | -------------------------------------------------------------------------- |
| 2.14    | 2026-12-01 | Amended   | Scope shell and frozen contexts; locks per DR-0012; RetentionPolicy errors |
| 2.13    | 2026-10-14 | Amended   | Align registry and MapBackend behavior authority with the source           |
| 2.12    | 2026-03-01 | Amended   | Move appendix content back to the appendix file                            |
| 2.11    | 2026-03-01 | Amended   | Inline the appendix content into the main record                           |
| 2.10    | 2026-02-20 | Amended   | Add explicit MapBackend selection to computation examples                  |
| 2.9     | 2026-01-31 | Clarified | Align canonicalization test wording with version-based stability           |
| 2.8     | 2026-01-31 | Clarified | Clarify deterministic plan normalization acceptance criteria               |
| 2.7     | 2026-01-31 | Clarified | Align immutability examples with attrs, tuples and the graph               |
| 2.6     | 2026-01-28 | Clarified | Clarify that cached_property relies on **dict** on older Python            |
| 2.5     | 2026-01-26 | Amended   | Split MapBackend strategy and diagnostics into DR-0029                     |
| 1.0     | 2026-01-21 | Accepted  | Initial version with a pyrsistent-only approach                            |
