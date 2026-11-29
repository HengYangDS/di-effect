# Design: Repair Resolution, The Run Boundary And Scope Teardown

## Context

See `proposal.md` for why and what. The facts below were read, and the rows run again, on 2026-11-29
at `dev` commit `7d5aa392f`; all paths are under `packages/di-effect-core/src/di_effect_core/` unless
they name a package.

- Run boundary. `Injector.run` is annotated `-> Result` and `AsyncInjector.run` `-> "Result"`. The
  synchronous path returns `computation.effect.run(...)` unchecked in two places of
  `injector/plan_ops/execute.py`; the asynchronous executor checks `is_result_instance` twice and
  raises `ContractError("Computation must return Result")`. A computation built with `Effect(lambda
  ctx: 42)` gave `42` from the first and `ContractError` from the second.
- Order. The compiler sorts a computation's dependencies by name (`compiler/core.py`). The
  synchronous `resolve_all`, used until a computation is compiled on its third run
  (`compile_threshold` 2), and the asynchronous `resolve_all` iterate the persistent map of
  `Computation.dep`, whose order follows the hash seed: with `PYTHONHASHSEED` 1 to 5 a computation
  with parameters `(y, x, z)` built its providers as `cba`, `cba`, `acb`, `cab` and `bca` on its first
  two runs and on the asynchronous path, and `abc` on its third run. The provider factories iterate a
  plain `dict` in declaration order.
- Asynchronous bridge. `register` wraps every provider or class of `AsyncInjector` in an asynchronous
  factory that calls it inline (`injector/resolve_ops/factory.py`); only the plain factory that
  `register_cached` stores reaches `run_sync_callable`, an executor wrapper of
  `concurrency/asyncio.py` with one caller. A class whose constructor sleeps 0.3 s let a 10 ms ticker
  run 6 times in 0.35 s. `resolve_all` gathers with a bare `asyncio.gather`: a sibling that sleeps
  0.2 s finished after its sibling's failure was raised.
- Events. The synchronous resolver emits `di.resolve.error` for nine exception types and the
  asynchronous one for ten; only the second includes `DependencyCycleError`. A two-key cycle gave two
  start events and no error event on the synchronous path. Both resolvers raise
  `DependencyNotFoundError` before any event. Anything outside the two lists, such as a
  `ZeroDivisionError` from a factory, emits no error event on either path.
- Scope events. `scope_context_base` of `injector/scopes.py` builds the hook context and both scope
  events and emits them without asking `has_listeners`; with no listener both events were built.
- Teardown. A request scope, a session scope when it is cleared, and the singleton cache when its
  registry version changes or `shutdown` releases it, all call `dispose_scope_instances` of
  `scope/runtime/cleanup.py`. It visits every value of the scope in key order, values bound by the
  caller included, calls `__exit__(None, None, None)` if the value has it and `close()` otherwise,
  gathers four exception types and `ContractError` into one `ContractError`, and lets any other
  exception stop it. A request-scoped object whose `close()` raised `OSError` left the second one
  unclosed; a context manager was exited and never entered; a value bound with `scope(conn=...)` was
  closed. No package or example registers a request-scoped or session-scoped dependency; the rule is
  described by `docs/architecture/lifecycle-and-diagnostics.md` and `docs/guides/perf/troubleshooting.md`.
  `__post_init__` and `__pre_destroy__`, which `shutdown` calls on singletons, are a separate rule that
  this Change keeps.
- Collectors. `infer_dependency_map` of `computation/marker_contracts.py` and `_collect_dep_map` of
  `injector/resolve_ops/factory.py` walk a callable's parameters with the same rules;
  `marker_coverage` and `Computation.validate_dependencies` repeat the walk. `cached_signature` is an
  unbounded `functools.cache` that holds every callable it saw.
- Limits. The singleton limit is checked by a private function in `scope/sync_ops.py` and by a copy in
  `scope/async_ops.py`; the depth limit by `resolve_registered` and by `AsyncResolver.resolve`.
- Global cache. `register_cached` registers a transient provider and keys its cache with
  `Scope.TRANSIENT.value`, a constant, beside the versions, the key and the caller's key.
- Capture. `IO.from_callable` and `BatchExecutor.execute_one` catch `DEFAULT_SAFE_EXCEPTIONS`
  themselves, beside `attempt` and `safe` of `result/safe.py`. No package or example calls either
  function; their tests do.
- `RetentionPolicy` raises `ContractError` for a wrong `max_generations` or `ttl_seconds`. Of the 15
  `ConfigError` raise sites of `di-effect-stdlib`, six reject an argument of a configuration loader:
  `load_pydantic_model` for a model class without `model_validate`, `load_config` for files without
  loaders, `load_config_file` for loaders that are not a mapping, a path without an extension and an
  extension without a loader, and `merge_mappings` for a layer that is not a mapping.
- `Computation` declares `metadata`, `policies` and `hooks`; only `Computation.map` reads them, to
  copy them, and the page `docs/guides/usage/enterprise-positioning.md` says that nothing else does.
- `DiContext` forwards five methods to one `Injector`, and `di.use` returns it. No package or example
  uses either; the glossary, the quick reference, the enterprise positioning page and the migration
  guide teach `di.use`. `di.pure` is used by six providers in two modules of `di-effect-adapters`,
  `di.injectable` by the cheat sheet and the quick reference.
- Benchmarks. `tests/benchmarks/README.md` recommends `--benchmark-min-rounds=50`, which the eleven
  benchmarks ignore because each fixes its rounds with `benchmark.pedantic`. The two compilation
  benchmarks differ in `auto_compile` only and both call `resolve`, which does not use the plan cache.
  The concurrent singleton benchmark drives `Injector` from eight threads and asserts one instance,
  which DR-0012 does not promise for that injector.

No consumer was found that the check of 2026-11-28 missed: the four guide pages of item 5, the two
pages of item 22 and the one page of O7 are those that the check and its reader named.

## Goals / Non-Goals

**Goals:**

- The rulings of DR-0004, DR-0010, DR-0011, DR-0014 and DR-0033 that the rows cite hold, each pinned
  by a test that fails on `7d5aa392f`.
- Each of the items of this group has the form that the judgment of 2026-11-28 admitted.
- Each rule has one owner: one run check, one dependency order, one collector, one check per limit, one
  capture rule, one teardown mechanism.

**Non-Goals:**

- New requirements for the injector. No capability under `openspec/specs/` owns the injector; its
  rulings live in the decision records, and requirements that restated them would be a second source
  (R4). A capability `dependency-injection` would join beside `layer-direction` if those rulings ever
  moved from the records into specifications.
- The wording of the records; `decision-record-amendments` amends it after this Change lands.
- Asynchronous teardown, a teardown for the transient scope, and a teardown that receives the
  exception of the scope's body; the decisions below say where each would join.
- What group C holds: the hook containment of U16, the hook manager of `AsyncInjector` (O6), the
  codes and the base class of the limit errors (U6, item 21), the capture rule itself (item 20) and
  the logging rule of item 22.

## Decisions

- **One run check (U3).** `require_result` in `injector/plan_ops/execute.py` raises
  `ContractError("Computation must return Result")` for a value that is not a Result, and both
  executors call it on the value of the effect; the two checks of the asynchronous executor become
  this one. `run` and `run_with_metrics` of both injectors are generic in the error and value types of
  the computation or the Result-returning callable that they take. `run_plan` keeps a bare `Result`,
  because an `ExecutionPlan` is not generic. No check looks inside a Result (decision 4).
  - Alternative: check in `Computation.from_function` only, as today; it does not see a hand-built
    computation, which is the case that diverges.
- **One order, by name (U4).** `dependency_items` beside the collector returns a dependency mapping's
  items sorted by name; the compiler, both `resolve_all` and both parameter resolvers of the provider
  factories iterate it.
  - Alternative: declaration order. The compiled plan sorts by name and a test pins it, and the
    persistent map of `Computation.dep` keeps no order to sort by; name order changes one path's
    meaning (the factories') where declaration order would change two.
- **Worker threads for synchronous providers (U5, item 10).** The asynchronous factories of
  `factory.py` call a synchronous provider or constructor with `asyncio.to_thread` after resolving its
  parameters on the loop, and so does `_call_factory` for the plain factory of `register_cached`;
  `run_sync_callable` leaves. `asyncio.to_thread` copies the context, so the resolution stack and the
  active scope are those of the caller.
  - Alternative: keep the executor wrapper. It forwards to the loop's executor and adds nothing that
    `to_thread` lacks (`layer-direction`: no passthrough wrapper).
- **Cancel the siblings (U5).** `resolve_all` of the asynchronous resolver starts one task per
  dependency, waits until all finish or one fails, cancels and awaits the rest, reads every failure so
  that asyncio reports none as never retrieved, and raises the first itself; the caller sees the
  exception type it sees today. A cancelled sibling may be creating an instance that another caller
  waits for: the waiter then receives a marker in place of the cancellation and tries again, so it
  becomes the creator. The cancellation of one caller's resolution never cancels another's.
  - Alternative: `asyncio.TaskGroup`. It cancels too, but raises an `ExceptionGroup` for a single
    failure, which changes the exception that every caller of `run` and `resolve` catches.
  - Alternative: build a shared instance in a task that the scope owns and shield every requester.
    The build would outlive a cancelled request scope and store into a scope that has ended.
  - Boundary: a provider that already runs in a worker thread finishes there; its instance is
    discarded and never cached, and a teardown that it enters after its scope ended is exited at once.
- **Every start ends with an end or an error (U7, O12).** Both resolvers emit `di.resolve.start` for
  a key before they look it up, and on any exception, of any type, emit `di.resolve.error` with it and
  raise it again. The two lists of exception types leave. A key without a registration reports the
  scope of the active request or session, as `DependencyNotFoundError` does. Tests read the cycle's
  path, entry point and key type from the error's context (DR-0033:199).
  - Alternative: add `DependencyCycleError` to the synchronous list, which leaves any other exception
    without an error event and two lists to keep equal.
- **Scope events only for listeners (U1).** `scope_context_base` asks `has_listeners` before it
  builds the hook context and each event, as every other emit site of the injector does.
- **Declared teardown, one `ExitStack` per scope (item 22, items 27 and 28).** `scope/runtime/teardown.py`
  holds `ScopeTeardown`: `enter` enters a context manager on its `ExitStack` and returns the value, so
  that an exit is registered only after its enter succeeded; `close` unwinds the stack in reverse
  order of entry, exits each with no exception, records each failure, and raises one failure as
  itself and several as one `ExceptionGroup`. The request scope and each session binding carry one in
  their `ScopeContext`, and `ScopeManager` one for its singletons; their ends call `close` where they
  called `dispose_scope_instances`, which leaves with `cleanup.py`. At registration a generator
  function, or a function decorated with `contextlib.contextmanager`, is a provider with a teardown:
  its factory returns the context manager, and the scope operation that creates the instance enters
  it on the stack of the scope that owns it. Registering such a provider for the transient scope, or
  an asynchronous generator function, raises `ValueError` or `TypeError`. Values bound by the caller
  and instances of providers without a teardown are never exited or closed. The provider's result
  decides its form when it is called: a generator becomes a context manager that delegates to it, a
  context manager is kept, anything else raises `TypeError`; so a generator function behind a plain
  decorator declares a teardown too. `__post_init__` runs on the value that a teardown yields once its
  exit is registered, on the caller's thread (the event loop's for `AsyncInjector`), so a failing
  `__post_init__` leaves the exit to the scope. A `ScopeTeardown` that has closed exits a teardown entered after it at once and raises
  `ContractError`, because an enter in a worker thread can finish after its scope ended. The singleton
  teardown that a registry change or a shutdown retires runs when the outermost version transition
  ends, after the injector holds the new version; its failure is raised then, and the release stands,
  because a teardown that has run cannot run again. Three pages link to
  `cleanup.py`: the architecture index links `teardown.py` in its place, and DR-0005 and DR-0011 name
  the module without a link as one that 0.5.0 removes, because `decision-record-amendments` rewrites
  those passages of their evidence sections (U40, U48).
  - Alternative: infer teardown from the returned object's `__enter__` or `close`. It would enter an
    object that only happens to be a context manager, such as a lock, at resolve, and it is the rule
    that items 27 and 28 found broken; the judgment chose the declared form.
  - Alternative: `ExitStack.close` alone. It throws an earlier failure into each later exit, so a
    generator provider's teardown would see an exception that is not its own; each teardown is
    exited with none.
  - Boundary: the teardown runs on the thread that ends the scope; for `AsyncInjector` that is the
    loop's, because its scopes end synchronously. An asynchronous teardown would join `AsyncScopes`
    with an `AsyncExitStack`; a teardown that sees the body's exception would pass it to `close`.
- **One check per limit (item 13).** `check_singleton_limit` in `scope/sync_ops.py` is called by both
  scope operation modules; `check_resolution_depth` in `injector/resolution.py` by both resolvers.
- **One collector (item 17).** `injectable_parameters` in `computation/marker_contracts.py` yields
  each parameter that the rules keep (not `self` or `cls`, not variadic) with its annotation or none.
  `infer_dependency_map`, `marker_coverage` and `validate_dependencies` read it, and the provider
  factories call `infer_dependency_map`; `_collect_dep_map` and `cached_signature` leave. A
  computation and a registration collect once, when they are built. `run` given a plain callable
  builds a computation on each call, so it reads the signature on each call.
  - Boundary: `get_type_hints_cached`, the type hints' own global cache, stays. Item 17 names the
    signature cache only, and the hints are the costlier half of a collection that `run` repeats for
    a plain callable; it would leave with a computation kept for each callable.
- **No scope in the global cache key (item 19).** The key keeps the two versions, the dependency key
  and the caller's key.
- **One capture rule (item 7).** `IO.from_callable` returns an `IO` of `attempt(fn)`.
  `attempt_async` joins `attempt` in `result/safe.py`, awaits a callable's awaitable under the same
  rule, and `execute_one` captures through it. Group C changes the rule in `result/safe.py` alone.
  - Alternative: remove both functions. `IO` would lose its only way to lift a plain callable, and
    `execute_all` would keep the same capture under another name.
- **Argument mistakes raise built-in exceptions (U20).** `RetentionPolicy` raises `TypeError` for a
  value of the wrong type and `ValueError` for a value out of range. In `di-effect-stdlib`
  `load_pydantic_model` (a model class without `model_validate`), `load_config_file` (loaders that are
  not a mapping) and `merge_mappings` (a layer that is not a mapping) raise `TypeError`, and
  `load_config` (files without loaders) `ValueError`; a path without an extension and an extension
  without a loader name a format that is not found, and keep `ConfigError` (decision 4).
- **Three fields leave `Computation` (O7).** `metadata`, `policies` and `hooks` leave, with what
  `map` copies and the paragraph of the enterprise positioning page.
- **`di` keeps `pure` and `injectable` (item 5).** `DiContext` and `di.use` leave; `di.pure` and
  `di.injectable` keep their names, because two modules of `di-effect-adapters` and two guide pages
  use them and they are thin functions, which DR-0031 allows. The four pages register and run on an
  `Injector`.
- **Benchmarks say what they measure (O9, O10, O11).** The README drops the minimum-rounds advice and
  says that each benchmark fixes its rounds. `test_compilation_without_cache` runs one computation on
  an injector whose plan cache is cleared before each round, and `test_compilation_with_cache` on one
  whose plan is cached; the benchmark page names them for the target "Plan compilation speedup". The
  concurrent benchmark drives `ThreadSafeInjector`, the variant that DR-0012 names for threads, and
  asserts no instance count, which `tests/unit/di_effect_core/injector/test_threading_concurrent.py` holds
  (decision 18).

## Files Shared With Group C

Group C follows this Change and starts from its tree. Both change these files:

- `injector/variants/core.py`: the run types here; the two timeout checks there (U14).
- `injector/variants/asyncio.py`: the run types here; the hook manager argument there (O6).
- `injector/scopes.py`: the listener check here; its type variable there (item 6).
- `computation/core.py`, `computation/io.py` and `concurrency/asyncio.py`: O7, items 7, 10 and 17
  here; the import path of `Effect` (item 23) and the type variables (item 6) there.
- `result/safe.py`: `attempt_async` here; the capture rule there (item 20).
- `scope/runtime/cleanup.py`: removed here, which removes its debug logging (the logging half of item
  22 is C's).
- `di_effect_stdlib/config/loaders/core.py`, `dispatch.py` and `merge.py`: U20 here; items 8, 9 and 11
  and U15 there.
- `docs/guides/reference/quick-reference.md` and `docs/guides/reference/glossary.md`: item 5 here; O6,
  item 3 and the import path of item 23 there.
- `CHANGELOG.md`, which every group extends.

Group D shares no file with this Change but `CHANGELOG.md`.

## Risks / Trade-offs

- [A consumer outside the repository relies on a scope closing an instance that has `close()`] →
  The changelog names the rule that replaces it: a generator provider. No package, example or guide
  but the two pages that this Change rewrites relies on it.
- [Every synchronous provider of `AsyncInjector` pays a thread hop] → DR-0010 rules it; a provider
  that must run on the loop is written as a coroutine function.
- [Name order changes the order in which a provider factory builds its parameters] → It was
  declaration order on that path only; the three other paths disagreed with it and with one another.
- [The first error event for a missing key reaches an observer that never saw one] → The metrics and
  OpenTelemetry plugins of `di-effect-observability` handle `di.resolve.error` after
  `di.resolve.start` already; their tests run in the suite.

## Migration Plan

One Change in one lane, landed by ETHOS's flow. The proposal of `ruling-and-code-repairs` records in a
commit of its own that group B left it as this Change. The changelog entry of the release that carries
it lists each removed name and each changed behaviour. Rollback is a revert of the Change's commits.

## Open Questions

None.
