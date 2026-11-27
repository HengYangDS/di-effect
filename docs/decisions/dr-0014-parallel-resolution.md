---
subject: di-effect:decision:dr-0014
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops/resolve.py
    - ../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py
decision_id: DR-0014
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-01-26
record_reviewed: 2026-11-15
---

# DR-0014: Synchronous Parallel Dependency Resolution

## Context

Parallelizing synchronous resolution could improve I/O performance, but the GIL limits CPU gains and
adds complexity to the core path.

The core question is whether the synchronous injector implements parallel dependency resolution.
Two invariants shape the answer:

- Determinism: the dependency resolution order stays predictable.
- Simplicity: the core sync path avoids unnecessary concurrency complexity.

The record requires two properties: no performance regression in the default path, and
compatibility with async resolution in [DR-0010](dr-0010-async-processing.md).

The record rests on three assumptions: most workloads remain sync, with async opt-in through
[DR-0010](dr-0010-async-processing.md); dependency order is meaningful for diagnostics; and the GIL
constrains CPU-bound parallelism in CPython. It excludes three things: a thread pool in the sync
path, hidden async execution under sync APIs, and an internal scheduler beyond the standard
library. It sets no performance budget of its own; the
[benchmark guide](../guides/perf/benchmarks.md) holds the targets.

The owners of the surrounding constraints are:

- The plan canonicalization contract belongs to [DR-0001](dr-0001-immutability.md), and dependency
  order matters for the diagnostics of a graph.
- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
  Typing comes from the standard library, and a backport needs
  [DR-0032](dr-0032-python-portability-boundary.md).
- If the question is revisited, standard-library executors or optional joblib come before a custom
  pool. `joblib` is the optional parallel extra of `di-effect-stdlib`.
- Version ranges belong to the package manifests, and simple value objects use attrs, never
  dataclasses. [CONTRIBUTING.md](../../CONTRIBUTING.md) states the conventions.

## Decision

The synchronous injector does not implement parallel dependency resolution. The record records this
as a rejected proposal: resolution runs one dependency at a time on the calling thread, in the
plan's dependency order.

Three rules guide the callers and the revisiting of this choice:

- Use `AsyncInjector` when concurrency is required. The sync path remains single-threaded.
- For I/O-bound work that cannot move to async, parallelize outside the injector boundary.
- Re-evaluate only with measured bottlenecks and deterministic subgraphs.

The derivation runs from the invariants to the design. The determinism invariant keeps the sync
path single-threaded. Simplicity and the GIL rule out a parallel executor in core synchronous
resolution. The concurrency requirement routes to `AsyncInjector` or to application-level
parallelism.

The [appendix](dr-0014-parallel-resolution/appendix.md) holds the decision tree, the boundary
diagram and three sketches.

## Alternatives Rejected

The record weighed two parallel forms and adopted neither:

| Option                         | In its favor                           | Why it was rejected                                            |
| ------------------------------ | -------------------------------------- | -------------------------------------------------------------- |
| A thread pool in the sync path | Potential speedups for blocking I/O    | Complexity limited gains, and it overlaps with `AsyncInjector` |
| A process pool                 | The record states nothing in its favor | High inter-process communication overhead                      |

Parallel sync resolution adds complexity and overlaps with the async injector. The selected
single-threaded path is simpler and deterministic. Its cost is that I/O-bound workloads need the
async path.

## Consequences and Boundary

The decision has two advantages: fewer concurrency bugs in the sync path, and an async path that
stays the dedicated concurrency mechanism. It carries one risk:

| Risk                        | Impact           | Level  | Mitigation                              |
| --------------------------- | ---------------- | ------ | --------------------------------------- |
| The sync path blocks on I/O | Lower throughput | Medium | Use `AsyncInjector` for those workloads |

The boundary of the record:

- It addresses parallel resolution in the synchronous injector only, and it applies to
  [di-effect-core](../../packages/di-effect-core/README.md).
- The sync injector remains single-threaded. Async resolution is covered by
  [DR-0010](dr-0010-async-processing.md).
- Sync resolution stays deterministic and single-threaded; async parallelism belongs to
  `AsyncInjector`.

## Evidence and Revisit

The kept owner of the sync path is
[`injector/resolve_ops/resolve.py`](../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops/resolve.py),
whose `resolve` walks one key at a time on the calling thread. The async path it routes to is
[`injector/variants/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py).

Checked on 2026-11-15 against the lane source with Python 3.12.16, the code stands against the
decision as follows:

- Two providers registered with the sync injector run on the calling thread.
- Before a plan is cached, a run resolves in the order of the computation's dependency mapping, a
  persistent map whose iteration order changes with the hash seed. Once a plan is compiled, the
  executor walks the plan's `precompiled`, `lazy` and `dynamic` lists, and the compiler fills them
  from the dependency items sorted by name. One computation with the signature `b, c, a` resolved
  `c, a, b` on its first two runs and `a, b, c` from the third, and a configuration with a compile
  threshold of one showed the same switch after its first run. The order is therefore stable
  within one plan and not across the switch.
- No module under `packages/di-effect-core/src` imports `concurrent.futures` or
  `multiprocessing`, and none constructs a `ThreadPoolExecutor`. The only executor call is
  `run_in_executor` in `concurrency/asyncio.py`, on the async bridge.
- `joblib` appears as an optional extra of `di-effect-stdlib`
  ([`runtime/parallel.py`](../../packages/di-effect-stdlib/src/di_effect_stdlib/runtime/parallel.py)),
  not in the core.

The original record's appendix carried a rejected thread-pool sketch and two working sketches;
they stay on the appendix page as illustrative code. The record's enterprise triggers for
re-evaluation remain part of the revisit condition below.

Tests: [`test_injector_resolution.py`](../../tests/unit/di_effect_core/test_injector_resolution.py)
and [`test_threading_concurrent.py`](../../tests/unit/di_effect_core/injector/test_threading_concurrent.py).

Related records: [DR-0010](dr-0010-async-processing.md) for the async path and
[DR-0012](dr-0012-thread-safety.md) for the thread-safety strategy.

Revisit only when synchronous resolution dominates measured latency, async migration is
impossible, the graph has stable parallel-safe subtrees, and measured blocking exceeds the
applicable service-level objective:

- Sync resolution is the bottleneck and async migration is impossible.
- The dependency graph shows stable, parallel-safe subtrees.
- Measured I/O blocking in the sync path exceeds the objective.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P2. The record
changed as follows:

| Version | Date       | Class   | Change                                          |
| ------- | ---------- | ------- | ----------------------------------------------- |
| 2.2     | 2026-01-26 | Amended | Centralize ADR budget targets in BENCHMARK_SPEC |
| 1.0     | 2026-01-21 | Amended | Rejected sync parallelism                       |
