---
subject: di-effect:decision:dr-0010
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py
    - ../../packages/di-effect-core/src/di_effect_core/injector/services/asyncio/resolver.py
decision_id: DR-0010
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-02-28
record_reviewed: 2026-11-15
---

# DR-0010: Async Injector Architecture

## Context

I/O-bound workloads benefit from async resolution and execution. The framework must provide an
async path while preserving the synchronous API and its semantics.

The question is how the framework can support async dependency resolution and execution without
breaking synchronous semantics. Two invariants shape the answer:

- Semantic parity: the async and sync paths produce equivalent results.
- Explicit opt-in: async behavior must not be implicit in the sync path.

The record sets six functional requirements:

- Support async resolution and execution.
- Provide a compatibility path for sync dependencies.
- Avoid third-party event loop dependencies.
- Preserve a deterministic ordering of dependency resolution results.
- Propagate exceptions as framework errors unless an explicit Result-safe API captures them.
- Preserve the Result boundary rules when async functions return raw values.

It rests on three assumptions:

- Async is opt-in: users select `AsyncInjector` explicitly for async workloads.
- Asyncio baseline: the default asyncio event loop is available on the supported runtimes.
- Mixed providers: `AsyncInjector` can handle sync and async providers, the sync ones through
  `run_sync_callable`.

It excludes three things:

- Alternative event loops: no uvloop and no third-party loop dependency in the core.
- CPU-bound parallelism: `AsyncInjector` is not a CPU parallelism tool.
- Implicit async: the sync `Injector` does not auto-detect and does not switch to async.

The record sets no performance budget of its own; the
[benchmark guide](../guides/perf/benchmarks.md) holds the targets.

Other owners set the constraints:

- Runtime: asyncio only, with no alternative event loop.
- Sync offload: the repo-owned `run_sync_callable` helper, which is executor-backed, carries sync
  work inside async flows.
- Async context managers come from the standard-library `contextlib.asynccontextmanager`.
- Request scope uses the standard-library `contextvars`.
- Core type variables follow [DR-0009](dr-0009-type-variable-management.md).
- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Project standard: simple value objects use
  [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- Dependency versions: the package manifest owns the ranges.
- Dependency reuse: prefer the standard library and repo-owned helpers, and avoid custom event loop
  wrappers.
- Compatibility and dependency policy are referenced here, not duplicated.

## Decision

The framework provides `AsyncInjector` in
[`injector/variants/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py)
with gather-based concurrency. Sync dependencies run through the repo-owned `run_sync_callable`
helper in
[`concurrency/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py),
which is executor-backed, when the relevant scope requires it.

| Invariant       | How the design guarantees it                         |
| --------------- | ---------------------------------------------------- |
| Semantic parity | The async path mirrors the sync resolution semantics |
| Explicit opt-in | A separate `AsyncInjector` API                       |

Two rules guide the choice of path: use `AsyncInjector` for I/O-bound workloads, and use the sync
`Injector` for CPU-bound work or existing code.

The design follows from the invariants in two steps. Semantic parity has `AsyncInjector` mirror the
sync behavior. Compatibility uses asyncio with the repo-owned `run_sync_callable` helper where sync
providers need executor-backed bridging.

The selected form gains I/O parallelism without altering the sync semantics. It requires users to
integrate it with async-aware code. The async path is opt-in, and the sync path remains the
default. `AsyncInjector` is the only async entry point, and the sync `Injector` stays unchanged.

The [appendix](dr-0010-async-processing/appendix.md) holds the boundary diagram.

## Alternatives Rejected

The record weighed two other forms and adopted neither:

| Option                   | In its favor                           | Why it was rejected                  |
| ------------------------ | -------------------------------------- | ------------------------------------ |
| Sync only                | Simplicity                             | Insufficient for I/O-heavy workloads |
| A third-party event loop | The record states nothing in its favor | Added dependency and complexity      |

Sync-only work has poor I/O throughput on async workloads. The selected `AsyncInjector` gains I/O
parallelism without altering sync semantics, and its cost is that users must integrate it with
async-aware code.

## Consequences and Boundary

The decision has two advantages: async resolution improves the throughput of I/O-heavy paths, and
the sync path stays stable. It carries three risks:

| Risk                       | Impact                                | Level  | Mitigation                                         |
| -------------------------- | ------------------------------------- | ------ | -------------------------------------------------- |
| Context switching overhead | Lower gains for CPU work              | Medium | Document the suitable scenarios                    |
| Sync bridging drift        | Sync providers diverge in async flows | Medium | The canonical helper, plus parity tests            |
| Ordering ambiguity         | Non-deterministic resolution          | Medium | Preserve the gather order and stable plan ordering |

The boundary of the record:

- It defines the async execution path without changing synchronous semantics, and it applies to
  [di-effect-core](../../packages/di-effect-core/README.md).
- The sync injector remains the primary API, and the async path is optional and explicit.
- `AsyncInjector` is the only async entry point, and the sync injector does not auto-detect and
  does not switch to async.
- Where a sync provider runs inside an async flow, the repo-owned executor-backed helper bridges
  it.

## Evidence and Revisit

The code owns the types: `AsyncInjector` in
[`injector/variants/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py),
`resolve_all` in
[`services/asyncio/resolver.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/asyncio/resolver.py),
and `run_sync_callable` in
[`concurrency/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py).
Checked on 2026-11-15 with Python 3.12, the code stands against the decision as follows:

- `resolve_all` builds one task per dependency, gathers them, and maps the results back by
  position. The order is the order of the dependency mapping, and names that the caller overrides
  are moved to the end of the result.
- The dependency mapping is a persistent map. `Computation.from_function` fills it from the type
  hints, so its iteration order is not signature order, and it changes with the hash seed. One
  computation listed the keys as `y, x, z` under one seed and `z, y, x` under another, and the
  resolved results followed the same order. The requirement of a deterministic result order is met
  only for a mapping whose order the caller controls.
- The gather order is preserved: the results keep the position of their tasks. A failing task
  stops the call with its exception, and the sibling tasks are not cancelled: in one probe a
  sibling coroutine ran to its end after the failure.
- Only one kind of provider runs through `run_sync_callable`: a factory registered with
  `register_cached`, whose creation runs in the executor. A factory given to `register` runs on the
  event-loop thread, whether it was written as a class, a sync function or a coroutine function. A
  sync provider that blocks therefore blocks the loop: in one probe a blocking provider delayed a
  ticker on the loop for as long as it blocked.
- An async computation returns its Result. An exception raised inside it reaches the caller
  unchanged.
- A computation that returns a raw value raises `ContractError` on both paths, whether the
  callable is async or sync. The one exception is a `Computation` assembled by hand with an effect
  that returns a raw value: the sync path returns that value unchecked, and the async path raises
  `ContractError`.
- The async path wraps nothing and converts no exception: a Result built inside the coroutine
  passes through to the caller.
- `AsyncInjector` enters its scopes through `contextlib.asynccontextmanager` in
  [`services/asyncio/scopes.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/asyncio/scopes.py).
- No core module imports uvloop. uvloop reaches the lockfile through the airflow and the prefect
  extras of the orchestration package, through `apache-airflow-core` and `prefect`, through
  `fastapi` and its `fastapi-cli`, and through `uvicorn` with the `standard` extra, which lists
  uvloop. No package manifest declares a core dependency on it.
- Result-safe helpers exist in
  [`result/safe.py`](../../packages/di-effect-core/src/di_effect_core/result/safe.py), where
  `attempt` and `safe` capture an exception into a Result.

The original record's appendix carried a sketch that declared its own registry, sorted the
dependency map by name and converted a raw return value into `Result.success`. The kept code does
none of these, so the sketch was dropped. [DR-0008](dr-0008-backports-integration.md) remains
historical context for the retired runtime backport paths.

Tests exercise both paths: [`test_asyncio.py`](../../tests/unit/di_effect_core/injector/test_asyncio.py),
[`test_async_flow.py`](../../tests/integration/di_effect_core/test_async_flow.py) and
[`test_scope_asyncio.py`](../../tests/unit/di_effect_core/test_scope_asyncio.py).

Related records: [DR-0008](dr-0008-backports-integration.md) for the retired runtime-backport
boundary, [DR-0012](dr-0012-thread-safety.md) for the thread safety strategy and
[DR-0013](dr-0013-progressive-compilation.md) for progressive compilation.

Revisit if the synchronous-provider bridge blocks the event loop or async resolution loses
deterministic gather ordering, cancellation, or Scope-version parity.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record
changed as follows:

| Version | Date       | Class    | Change                                                     |
| ------- | ---------- | -------- | ---------------------------------------------------------- |
| 2.3     | 2026-02-28 | Amended  | Doc maintenance: update Result import paths                |
| 2.2     | 2026-01-26 | Amended  | Rename the dependency node ids to providers in the diagram |
| 1.0     | 2026-01-21 | Accepted | Initial async direction                                    |
