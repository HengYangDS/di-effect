---
subject: di-effect:decision:dr-0012
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py
    - ../../packages/di-effect-core/src/di_effect_core/scope/manager.py
decision_id: DR-0012
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-01-26
record_reviewed: 2026-11-15
---

# DR-0012: Thread Safety Strategy

## Context

Injectors often run in multi-threaded environments. Full thread safety adds overhead, so the
framework needs an explicit strategy that keeps the fast path lean.

The core question is how the framework provides thread safety without imposing unnecessary overhead
on single-threaded use. Two invariants shape the answer:

- Safety: concurrent reads are safe.
- Predictability: write paths are serialized where needed.

The record requires four properties: a thread-safe injector variant; no locking on read-heavy paths;
a lightweight default path; and Scope writes serialized with one lock per Scope instance.

The record rests on three assumptions: the registry, graph and plan are immutable
([DR-0001](dr-0001-immutability.md)); users select the thread-safe variant explicitly; and thread
safety is per process, with no cross-process coordination. It excludes three things: lock-free
writes, because the Scope write path stays locked; a global lock across all injectors; and thread
pooling, which is not part of the strategy. It sets no performance budget of its own; the
[benchmark guide](../guides/perf/benchmarks.md) holds the targets.

The owners of the surrounding constraints are:

- Immutability of the core structures: [DR-0001](dr-0001-immutability.md).
- Scope binding and its version: [DR-0001](dr-0001-immutability.md) and
  [DR-0005](dr-0005-scope-abstraction.md).
- Scope writes: the locks apply to the mutable Scope store only.
- Map backend choice is process-wide and must not vary across threads:
  [DR-0029](dr-0029-mapbackend-strategy.md).
- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. The
  [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
  Typing comes from the standard library, and a backport needs
  [DR-0032](dr-0032-python-portability-boundary.md).
- Dependency policy: locks come from the standard library, and no bespoke concurrency stack enters
  the core.
- Dependency reuse: prefer mature packages that the package manifest declares, and avoid bespoke
  frameworks.
- Version ranges belong to the package manifests, and simple value objects use attrs, never
  dataclasses. [CONTRIBUTING.md](../../CONTRIBUTING.md) states the conventions. Compatibility and
  dependency policy are referenced here, not duplicated.

## Decision

The framework provides an explicit `ThreadSafeInjector` in
[`injector/variants/threading.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py).
The default `Injector` in
[`injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)
stays non-thread-safe.

The safe variant guards Scope writes with one reentrant lock per Scope instance, and reads of the
immutable caches run without a lock. The variant must not admit mixed-version instances within a
Scope.

| Invariant        | How the design guarantees it         |
| ---------------- | ------------------------------------ |
| Safe concurrency | Lock-free reads, locked Scope writes |
| Predictability   | An explicit thread-safe variant      |

Guidance for callers follows. Use `ThreadSafeInjector` in multi-threaded environments and the
default `Injector` for single-threaded or async-only workloads. The derivation runs from the
invariants to the design: the safety invariant gives lock-free reads with locked Scope writes, and
the performance requirement gives an opt-in variant instead of a default cost for every user.

The [appendix](dr-0012-thread-safety/appendix.md) holds the boundary diagram and a sketch of the
Scope write path.

## Alternatives Rejected

The record weighed two other forms and adopted neither:

| Option             | In whose favor                         | Why it was rejected      |
| ------------------ | -------------------------------------- | ------------------------ |
| Always thread-safe | The record states nothing in its favor | Overhead for all users   |
| A runtime switch   | The record states nothing in its favor | Complexity and ambiguity |

The record also weighed a single-threaded-safe injector only, whose strength it gives as simpler
configuration and whose constraint it gives as added overhead to all users. The selected variant
instead lets users opt in to safety where the scope requires it; its cost is that users must know
about it, and the documentation carries that awareness.

## Consequences and Boundary

The decision has two advantages: users choose the performance trade-off, and threaded environments
stay safe. It carries one risk:

| Risk                  | Impact           | Level  | Mitigation                       |
| --------------------- | ---------------- | ------ | -------------------------------- |
| Wrong injector choice | Concurrency bugs | Medium | Clear documentation and defaults |

The boundary of the record:

- It defines thread-safety rules for the core registries and scopes, and for the injectors. User
  concurrency models are out of scope, and it applies to
  [di-effect-core](../../packages/di-effect-core/README.md).
- Lock-free writes are out of scope; Scope writes stay locked for correctness.
- Only Scope writes are locked. Immutable structures remain lock-free across threads.
- The scope stays version-bound; a version switch requires a new scope.

## Evidence and Revisit

The kept owners of these facts are:

- The variant:
  [`injector/variants/threading.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py),
  which gives its Scope a reentrant lock.
- The default variant:
  [`injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py),
  whose Scope gets no lock.
- The locking and the read path:
  [`scope/manager.py`](../../packages/di-effect-core/src/di_effect_core/scope/manager.py). Its
  `_cached_instance` reads the immutable caches without a lock, and version transitions and
  resolution custody take the lock.
- The singleton write path:
  [`scope/sync_ops.py`](../../packages/di-effect-core/src/di_effect_core/scope/sync_ops.py).

Checked on 2026-11-15 against the lane source with Python 3.12.16, the code stands against the
decision as follows:

- The default injector's Scope carries no lock, and the thread-safe variant's Scope carries one
  `RLock`.
- Thirty-two threads resolving one singleton through the thread-safe variant receive one instance.
  The same run through the default injector also receives one instance in this probe; the default
  injector offers no guarantee, and the probe does not reproduce a race.
- A re-registration moves the injector version and the Scope version together, and a resolve after
  the move creates a new instance, so the Scope does not hand out an instance of the old version.
- Eight threads reading one singleton concurrently receive one instance.

Tests exercise the variant:
[`test_threading.py`](../../tests/unit/di_effect_core/injector/test_threading.py) and
[`test_threading_concurrent.py`](../../tests/unit/di_effect_core/injector/test_threading_concurrent.py),
which covers singleton uniqueness under contention, request-scope isolation across threads, session
sharing, transient creation and the absence of deadlock on a complex graph.

Related records: [DR-0001](dr-0001-immutability.md) for immutability,
[DR-0005](dr-0005-scope-abstraction.md) for the scope abstraction and
[DR-0029](dr-0029-mapbackend-strategy.md) for the map backend.

Revisit if `ThreadSafeInjector` permits mixed-version instances or locked writes cease to protect
concurrent readers. Changing the default injector's concurrency contract requires explicit review.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record
changed as follows:

| Version | Date       | Class    | Change                                          |
| ------- | ---------- | -------- | ----------------------------------------------- |
| 2.2     | 2026-01-26 | Amended  | Centralize ADR budget targets in BENCHMARK_SPEC |
| 1.0     | 2026-01-21 | Accepted | Initial thread safety strategy                  |
