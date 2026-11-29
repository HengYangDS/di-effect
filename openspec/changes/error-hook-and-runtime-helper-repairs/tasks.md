# Tasks

## 1. Runtime helpers and the limit errors

- [x] 1.1 Remove `runtime/resilience.py`, the four helpers of `concurrency/asyncio.py`,
      `attempt_async`, the `resilience` extra with `tenacity`, its optional-registry and catalog
      records, and their tests; done when no package, example, page or test names a removed name and
      the guide's `asyncio.timeout` example runs.
- [x] 1.2 Remove the two timeout fields of `ResourceLimits`, their checks, `exceptions/runtime/
      timeouts.py` and the two constants, and rewrite the tuning guide's examples; done when a test
      sees `ResourceLimits` and `DIConfig.to_dict` without the two keys.
- [x] 1.3 Copy errors through one private helper in `with_context` and `with_code`, move the limit
      base to the public `ResourceLimitError` under `Error` in `exceptions/runtime/limit.py`, give the
      three limit errors `DI-LIMIT-001` to `-003` and `ConfigError` `DI-CONFIG-001`; done when tests
      see both methods return the same class with merged context for the two resolution and three
      limit errors, a limit error keep eight of twenty context keys, the new codes, and the new MRO.

## 2. One capture rule

- [x] 2.1 Add `captured` to `result/safe.py`, give `attempt` `exceptions=`, route `attempt`, `safe`,
      `map_safe` and `flat_map_safe` through it, and remove `DEFAULT_SAFE_EXCEPTIONS`; done when tests
      see a plain `Exception` subclass captured, a framework `Error` and a `BaseException` raised, and
      `exceptions=` narrow each function.
- [x] 2.2 Move `SimpleObservable.subscribe` and `run_saga` to `captured`, compensating before an
      uncaptured exception is raised again, and roll back `transaction_scope` on any exception in both
      binding modules; done when tests see a saga compensate a plain `Exception` subclass and a
      `ContractError`, and both transaction scopes roll back for both.

## 3. Hooks

- [x] 3.1 Add `contained` to `hooks/core.py` and run handlers, the sampler, `setup`, `teardown` and
      `_emit_on_resolve` inside it; turn any `manifest()` failure into `ContractError`; make
      `HookEventBus.publish` return its event; done when tests see a handler's `OSError`,
      `ZeroDivisionError` and `AssertionError` logged once at warning level with a traceback while
      `resolve` returns, `CancelledError` pass, and an `on_resolve` `OSError` logged with the proxy
      still usable.
- [x] 3.2 Remove `optional/hooks.py`, `optional_event`, `serde/hooks.py`, the `encode` hookspec,
      `call_hook_collect` and `get_global_hooks` with its state; done when no package, page or test
      names them.
- [x] 3.3 Give `AsyncInjector` `hooks=`, add a read-only `hooks` property to both injectors, move the
      27 reads and the two protocols to it, remove the `_hooks` property and setter, and update the
      three guide pages; done when a test sees a plugin given to `AsyncInjector(hooks=…)` receive the
      resolve events and an assignment to `hooks` refused.

## 4. Encoder and graph

- [x] 4.1 Merge the two encoder fallbacks into one without an address, catch `Exception` in
      `safe_encode`, drop the guard of `SafeJSONEncoder.default` and the address of the cycle marker;
      done when tests see the four `repr` failures encoded, by `safe_encode` and by
      `json.dumps(cls=SafeJSONEncoder)`, and a plain object encode to the same text in two processes.
- [x] 4.2 Number the Mermaid nodes, freeze the graph's statistics, check both keys in `add_edge`,
      and export JSON with `json`; done when tests see `cache.redis` and `cache_redis` get distinct
      identifiers, an assignment into `scope_distribution` refused, and `add_edge(Foo, "raw")` raise
      `TypeError`, and the doctor snapshot is regenerated.

## 5. Configuration and serialization of the standard library

- [x] 5.1 Make a populated `BaseConfig` refuse assignment and deletion; done when a test sees
      `AttributeError` for both after `from_dict`.
- [x] 5.2 Remove `interop/serialization.py`, the stdlib's orjson, msgpack and msgspec records and
      extras, the core's orjson record and extra, and their catalog records, and relock; parse
      JSON configuration with `json.loads`; done when the registry and extra tests pass on the
      remaining records.
- [x] 5.3 Remove `load_env_file_fallback` and its parser, and call `load_env_file` from the quant
      example and the service tests; done when the `.env` tests pass on python-dotenv alone.
- [x] 5.4 Remove the read side of `config/loaders/formats/toml.py` and read TOML with `tomllib` in
      its six package callers and the tests; done when no package or test names a removed function.
- [x] 5.5 Move `di_effect_core.config.env` to `di_effect_stdlib.config.environ` and
      `di_effect_core.config.parse` to `di_effect_stdlib.casting.parse`, update the seven importers
      and the tests, and remove `di_effect_stdlib.serialization`; done when no package or test imports
      `di_effect_core.config`.

## 6. Types and structure

- [x] 6.1 Remove `types.py` and declare every type parameter with the syntax of Python 3.12 in the
      eight importing and twelve declaring modules; done when no package declares a classic
      `TypeVar` and the `types` session passes.
- [x] 6.2 Type the signature-keeping decorators of design decision 10 as `[**P, T]`; done when ty,
      run with the repository's configuration over a scratch module that applies each decorator,
      reports each decorated function with its parameters, and the `types` session passes.
- [x] 6.3 Move `runtime/effect.py` to `effect/core.py`, rename Layer 1 of `core-layers`, and update
      the importers, the example and the pages; done when the import contracts pass and no package,
      example, page or test names the old path.
- [x] 6.4 Add the property tests of the laws of Result and Effect; done when they pass under
      `DI_EFFECT_PROPERTY_TESTS=1`.

## 7. Event names

- [x] 7.1 Add `events/names.py` and use its constants at every emit site and in the metrics and
      OpenTelemetry plugins; done when no package spells an event name as a literal outside the module,
      the three plan events staying declared as the design's open question takes them.

## 8. Records and the whole

- [x] 8.1 Add the changelog entry that names each removed name, each new code and each changed
      behaviour, and remove the `Added` bullet of `attempt_async`; done when the entry lists every
      bullet of the proposal's impact.
- [x] 8.2 Run the gates that run alone and the unit suite of the nine packages on the lane's working
      tree; done when all pass on the tree that is committed.

## Workflow follow-up

- Record in the proposal of `ruling-and-code-repairs`, in a commit of its own after this Change's,
  that group C left it as this Change, and in the proposal of `decision-record-amendments` that
  DR-0021's sentence on the fallback `.env` parser needs amending.
- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change.
