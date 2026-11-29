# Tasks

## 1. One run boundary and one order

- [x] 1.1 Add `require_result` to `injector/plan_ops/execute.py`, call it on the effect's value in both
      executors, and type `run` and `run_with_metrics` of both injectors by the computation they take;
      done when a test that runs a hand-built computation returning `42` gets `ContractError` from
      `Injector.run`, and a test that reads both return annotations finds them parameterized.
- [x] 1.2 Add `dependency_items` beside the collector and iterate it in the compiler, in both
      `resolve_all` and in both parameter resolvers of the provider factories; done when a test that
      gives each path a mapping in reverse name order sees the providers built in name order.

## 2. The asynchronous resolver

- [x] 2.1 Call synchronous providers and constructors of `AsyncInjector` with `asyncio.to_thread`, and
      remove `run_sync_callable`; done when a test sees a registered class built off the loop's thread
      and a 10 ms ticker keep running while a provider blocks.
- [x] 2.2 Cancel the sibling resolutions of `resolve_all` after a failure and raise that failure;
      done when a test sees a slow sibling cancelled and the caller receive the failure's own type,
      another caller that waits for the cancelled sibling's instance build it itself, and no failure
      left unretrieved.

## 3. Events

- [x] 3.1 Emit `di.resolve.start` before the lookup and `di.resolve.error` for any exception on both
      resolvers, removing the two lists of exception types; done when tests see a start and an error
      event for a synchronous cycle and for an unregistered key on both paths, and read the cycle's
      path, entry point and key type from the error's context.
- [x] 3.2 Build scope events only when the hook manager has listeners; done when a test sees no scope
      event built for an injector without listeners.

## 4. Declared teardown

- [x] 4.1 Add `ScopeTeardown` in `scope/runtime/teardown.py` and give the request scope, each session
      binding and the singleton cache one each; done when its tests see teardowns run in reverse order
      of entry, every teardown run after an `OSError`, one failure raised as itself and several as one
      `ExceptionGroup`.
- [x] 4.2 Classify a generator function or a `contextlib.contextmanager` function as a provider with a
      teardown at registration, enter it in the scope that owns the instance, refuse it for the
      transient scope and refuse an asynchronous generator function; done when tests see request,
      session and singleton teardowns run at their ends on both injectors, a bound value and an
      instance with `close()` left untouched, the two refusals, a generator provider behind a plain
      decorator, `__post_init__` on the yielded value and on the event loop, a failing `__post_init__`
      leaving the exit to the scope, an enter after the scope ended exited at once,
      and a singleton teardown's failure raised after the registration that retired it completed.
- [x] 4.3 Remove `scope/runtime/cleanup.py` and its callers, and rewrite the teardown passages of
      `docs/architecture/lifecycle-and-diagnostics.md` and `docs/guides/perf/troubleshooting.md`; done
      when no module, guide or architecture page names `dispose_scope_instance` or says that a scope
      closes an instance, and no page links to `cleanup.py`.

## 5. One owner for each rule

- [x] 5.1 Check the singleton limit in `check_singleton_limit` and the depth limit in
      `check_resolution_depth`, each called from both paths; done when the limit tests pass and each
      limit error is raised in one place.
- [x] 5.2 Add `injectable_parameters`, read it in `infer_dependency_map`, `marker_coverage` and
      `validate_dependencies`, build the provider factories from `infer_dependency_map`, and remove
      `_collect_dep_map` and `cached_signature`; done when the computation, factory and marker tests
      pass and no module of the core caches signatures.
- [x] 5.3 Drop the scope from the global cache key; done when a test reads a key without
      `Scope.TRANSIENT.value`.
- [x] 5.4 Capture in `IO.from_callable` through `attempt` and in `execute_one` through a new
      `attempt_async` of `result/safe.py`; done when a test sees `attempt_async` follow the rule of
      `attempt` and no other module of the core catches `DEFAULT_SAFE_EXCEPTIONS`.

## 6. Removals and argument checks

- [x] 6.1 Remove `metadata`, `policies` and `hooks` from `Computation` and its `map`, and the
      paragraph of `docs/guides/usage/enterprise-positioning.md` that describes them; done when the
      computation tests pass without them.
- [x] 6.2 Remove `DiContext` and `di.use`, and teach the `Injector` on the glossary, the quick
      reference, the enterprise positioning page and the migration guide; done when no page or module
      names `di.use` and the guide snippets that the suite runs pass.
- [x] 6.3 Raise `TypeError` or `ValueError` from `RetentionPolicy` and from the four loader checks of
      `di-effect-stdlib` that the design names, keeping `ConfigError` for the two that name a format;
      done when a test for each of the six checks and for both `RetentionPolicy` fields expects the
      exception the design gives.

## 7. Benchmarks

- [x] 7.1 Drop the minimum-rounds advice from `tests/benchmarks/README.md` and say that each benchmark
      fixes its rounds; done when the README names no option that the benchmarks ignore.
- [x] 7.2 Make the two compilation benchmarks run one computation with a cleared and with a cached
      plan, and name them on `docs/guides/perf/benchmarks.md` for "Plan compilation speedup"; done when
      the benchmark module runs and the page names no target without a benchmark that it can be
      compared with.
- [x] 7.3 Drive the concurrent singleton benchmark with `ThreadSafeInjector` and drop its instance
      assertion; done when the benchmark runs and asserts no count.

## 8. Records and the whole

- [x] 8.1 Add the changelog entry that names each removed name and each changed behaviour; done when
      the entry lists every bullet of the proposal's impact.
- [x] 8.2 Run the thirteen gates that run alone and the unit suite of the nine packages on the lane's
      working tree; done when all pass on the tree that is committed.

## Workflow follow-up

- Record in the proposal of `ruling-and-code-repairs`, in a commit of its own after this Change's,
  that group B left it as this Change.
- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change.
