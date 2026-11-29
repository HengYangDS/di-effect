# Proposal: Repair Resolution, The Run Boundary And Scope Teardown

## Why

This is group B of the Change `ruling-and-code-repairs`, which leaves it as a Change of its own
(decision 21). It repairs the injector, the registry, the scopes and the computation of `di-effect-core`,
and the benchmarks, where the code breaks a ruling in force or where the judgment of 2026-11-28 found a
third form better than both the code and the record. Unit, finding, decision and item numbers are those
of the study `docs/research/ruling-and-code-differences.md` and its pages. Each row was run again on
2026-11-29 at `dev` commit `7d5aa392f`, and each still holds:

- `Injector.run` returns the raw value of a hand-built computation where `AsyncInjector.run` raises
  `ContractError`, and both are typed `-> Result` with no type arguments (U3).
- The order in which a computation's providers are built changes from process to process, and between
  the first runs of one computation and the third (U4).
- After a failure the asynchronous resolver lets sibling resolutions run on, and a synchronous provider
  given to `AsyncInjector.register` runs on the event loop and stalls it (U5).
- A cycle on the synchronous path, and an unregistered key on both paths, emit no resolve error event,
  so an observer that opened a span on the start event never closes it (U7, O12).
- A scope stops releasing its resources at the first `OSError`, calls `__exit__` on an object it never
  entered, and closes values that the caller bound to it (items 27 and 28, item 22).
- Scope events are built when nothing listens (U1); `RetentionPolicy` rejects an argument with a
  framework error (U20); three fields of `Computation` are carried and never read (O7); three
  benchmark rows say or assert what the code does not do (O9, O10, O11).

The judgment of 2026-11-28 adds the items of this group: `DiContext` and `di.use` (item 5), the capture
sites outside the safe API (item 7), the bridge `run_sync_callable` (item 10), the limit checks repeated
for each resolver (item 13), three dependency collectors and a global signature cache (item 17), the
scope slot of the global cache key (item 19), and the scope's teardown (item 22).

## What Changes

- Both `run` methods are typed by the computation they run, and both refuse a return that is not a
  Result with `ContractError` (U3). A nested Result stays a rule for authors (decision 4).
- Every path resolves a computation's or a provider's dependencies in one order, by parameter name, the
  order that the compiled plan already uses (U4).
- The asynchronous resolver runs every synchronous provider through `asyncio.to_thread`, which replaces
  `run_sync_callable` (item 10), and cancels the sibling resolutions after a failure, then raises that
  failure (U5).
- Every resolve that emits a start event emits an end or an error event, also for a cycle and an
  unregistered key, on both paths (U7, O12).
- A scope builds its events only when its hook manager has listeners (U1).
- A provider declares its teardown by its form: a generator function, or a function decorated with
  `contextlib.contextmanager`, whose yielded value is the instance. The request scope, the session scope
  and the singleton cache each hold one `ExitStack`; at their end each runs every teardown that it
  entered, in reverse order of creation, and raises one failure as itself and several as one
  `ExceptionGroup` (item 22, which repairs items 27 and 28). An instance that only has `close()` or
  `__exit__` is no longer closed by the scope.
- `RetentionPolicy` raises `TypeError` or `ValueError` for a wrong argument; of the six argument checks
  of the configuration loaders of `di-effect-stdlib`, four raise a built-in exception and two keep
  `ConfigError` (U20, decision 4).
- `Computation.metadata`, `policies` and `hooks` leave (O7, decision 17).
- `DiContext` and `di.use` leave; `di.pure` and `di.injectable` keep their names; the glossary, the
  quick reference, the enterprise positioning page and the migration guide teach the `Injector` (item 5).
- `IO.from_callable` captures through `attempt`, and `BatchExecutor.execute_one` through its asynchronous
  form `attempt_async`, which joins the safe API (item 7).
- The singleton limit and the depth limit are each checked in one function (item 13).
- One collector walks a callable's parameters for the computation, the provider factories and the
  marker checks, and `cached_signature` with its global cache leaves (item 17).
- The global cache key loses the scope, which is constant (item 19).
- The benchmark README drops the minimum-rounds advice, the compilation benchmarks run a computation
  with and without its cached plan, and the concurrent benchmark drives `ThreadSafeInjector` without
  asserting one instance (O9, O10, O11, decision 18).

Out of scope: the wording of the decision records, which the Change `decision-record-amendments`
amends after this Change lands; the logging rule of item 22, which group C holds (this Change removes
the module `scope/runtime/cleanup.py` and its debug logging with it); the hook containment of U16 and
the hook manager of `AsyncInjector` (O6), which group C holds; and an asynchronous teardown, which no
consumer needs yet.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: the scenario "governed surface reuses the canonical owner directly" of the
  requirement "Governed Runtime Capabilities Use Canonical Owners Directly" names the standard library's
  `asyncio.to_thread` in place of a module of the core that does not exist (item 10, decision 2).

## Impact

- Behaviour that a caller sees, all in `di-effect-core` unless named: a hand-built computation whose
  effect returns a raw value raises `ContractError` from `Injector.run`; providers are built in name
  order; a synchronous provider of `AsyncInjector` runs in a worker thread; a failed asynchronous
  resolve cancels its siblings; the synchronous path emits one more event for a cycle, and both paths
  emit a start and an error event for an unregistered key; a scope exit closes only what a provider
  declared, in reverse order of creation, and raises its failures as themselves or as one
  `ExceptionGroup` in place of `ContractError`; registering a provider with a teardown for the
  transient scope, or an asynchronous generator provider, raises; `RetentionPolicy` and four loader
  checks of `di-effect-stdlib` raise built-in exceptions; `Computation` loses three fields;
  `DiContext`, `di.use`, `run_sync_callable`, `cached_signature`, `dispose_scope_instance` and
  `dispose_scope_instances` leave; the safe API gains `attempt_async`. The changelog of the release that
  carries this Change names each.
- Files: the injector, registry, scope, computation, concurrency and result modules of `di-effect-core`
  that the design names; three loader modules of `di-effect-stdlib`; two provider modules of
  `di-effect-adapters` keep `di.pure` unchanged; the benchmarks and their two pages; four guide pages
  for item 5 and two pages for item 22; the delta of `layer-direction`; the proposal of
  `ruling-and-code-repairs`, amended in a commit of its own.
- Shared with group C: the design names each file that both groups change.
