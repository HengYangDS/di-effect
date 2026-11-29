# Design: Repair Errors, Hooks And Runtime Helpers

## Context

See `proposal.md` for why and what. The facts below were read, and the rows run again, on 2026-11-30
at `dev` commit `a7c8c87d8`; all paths are under `packages/di-effect-core/src/di_effect_core/` unless
they name a package.

- Encoder. `safe_encode` (`serde/core.py`) catches six exception types around its dispatch, and its
  two fallbacks, `_safe_fallback` and `_fallback_repr`, catch four around `repr` and then write
  `<Unrepresentable T at 0x…>`. `SafeJSONEncoder.default` catches five and hands the rest to
  `json.JSONEncoder.default`, which raises `TypeError`. The cycle marker `<CycleDetected: T at 0x…>`
  also writes an address. A plain object falls back to `object.__repr__`, whose text holds the address.
- Errors. `Error.with_context` and `with_code` rebuild the error as `self.__class__(message, code=…,
  **context)`, which raises `TypeError` for every class whose constructor takes other arguments: the
  two resolution errors and the three limit errors. `_ResourceLimitError` (`exceptions/runtime/
  _resource_limit.py`) derives from `ContractError`, so the limit errors report `DI-CONTRACT-001`, and
  it assigns `self.context` past the bound of eight keys that `Error.__init__` applies. `ConfigError`
  has no `default_code`. The other codes follow `DI-<AREA>-001`: `DI-CONTRACT`, `DI-INJECT`,
  `DI-GRAPH`, `DI-REG`, `DI-OPT`, `DI-SCOPE`. `events/payloads.py` copies `error.code` into every error
  event, so a new code reaches every plugin.
- Graph. `_mermaid_id` (`graph/core.py`) replaces every character outside `[0-9A-Za-z_]` with `_`,
  so `name:cache.redis` and `name:cache_redis` share an identifier. `GraphStatistics`
  (`graph/stats.py`) is frozen but holds a plain `dict`, and `to_dict` returns that dict. `add_edge`
  stores what it is given; `keys/normalize.py` has `ensure_dep_key`, which refuses a value that is not
  a `TypeKey` or `NameKey`. The JSON export prefers orjson when it is installed.
- Timeouts. `ResourceLimits` (`injector/config.py`) has `resolution_timeout_ms` and
  `factory_timeout_ms`, from two constants of `constants.py`; `injector/variants/core.py` checks that
  they are positive, and `exceptions/runtime/timeouts.py` defines two errors that only
  `runtime/resilience.py` raises. `DIConfig.to_dict` carries both into the diagnostics payload.
- Configuration object. `BaseConfig._populate` (`di-effect-stdlib`, `config/base.py`) sets each field
  with `setattr`, and nothing refuses a later assignment.
- Hooks. `HookManager.call_hook` and `call_hook_collect` (`hooks/core.py`) catch six exception types
  from a handler and log them at debug level; the sampler catches the same six; a plugin's `setup` and
  `teardown` catch four. Anything else, `OSError` and `AssertionError` among them, propagates out of
  `resolve` and `run`. `HookEventBus.publish` (`events/bus/hooks.py`) wraps whatever escapes in a
  `Failure`. `_emit_on_resolve` (`optional/core.py`) swallows six types silently and lets the rest
  escape on the first attribute read of the proxy.
- Hook manager. `Injector` takes `hooks=` and stores it as `_hooks`; `AsyncInjector` takes `config`
  only and exposes `_hooks` as a property with a setter, which six tests use. Nine modules of
  `injector/` read `_hooks` 27 times, and the two injector protocols declare it. `get_global_hooks`
  has two callers, `optional/hooks.py` and `serde/hooks.py`, and no injector emits to it.
- Capture. `result/safe.py` captures the eight types of `DEFAULT_SAFE_EXCEPTIONS` in `attempt`,
  `attempt_async`, `safe`, `map_safe` and `flat_map_safe`; only the last three take `exceptions`.
  `attempt` has three package callers (`computation/io.py`, `di-effect-stdlib`'s `casting/core.py`
  and `config/_env_values.py`); `attempt_async` has one, `BatchExecutor.execute_one`. The tuple itself
  is imported by `run_saga` and `SimpleObservable.subscribe` (`di-effect-orchestration`) and by both
  `transaction_scope` modules (`di-effect-adapters`). A step or a body that raises a plain `Exception`
  subclass gets no compensation and no rollback.
- Runtime helpers. `runtime/resilience.py` holds `RetryStrategy`, `CircuitBreaker`, `retry`,
  `with_timeout` and `guard`; `concurrency/asyncio.py` holds `gather_with_limit`, `map_async`,
  `BatchExecutor` and `bulkhead` beside `get_event_loop_safe` and `get_loop_resource`, which
  `scope/runtime/waiters.py` and `runtime/cache.py` import. No package or example outside the core
  uses the nine.
- Serialization. `di-effect-stdlib`'s `interop/serialization.py` holds orjson, msgpack and msgspec
  helpers and `json_dumps`/`json_loads`; only `json_loads` has a package caller, the JSON
  configuration parser. `di_effect_stdlib.serialization` is an empty package.
- Readers. The fallback `.env` parser of `config/loaders/formats/dotenv.py` (`di-effect-stdlib`) runs
  only when python-dotenv is absent, and gave the same mapping as `dotenv_values` on a probe file. The
  read side of `config/loaders/formats/toml.py` wraps `tomllib`; it refuses a byte-order mark with
  `UnicodeDecodeError` where `tomllib` refuses it with `TOMLDecodeError`. `config/env.py` and
  `config/parse.py` of the core have seven package importers and no core importer.
- Type variables. `types.py` declares eight `TypeVar`s; twelve import lines use them, and 21 classic
  `TypeVar`s sit in twelve more modules beside 47 generics that already use the syntax of Python 3.12.
- Event names. The ten event names are string literals at the emit sites and in the two plugins of
  `di-effect-observability` that read them; `events/` declares none.
- `Effect` sits in `runtime/effect.py`, which the import contract `core-layers` names as Layer 1.

## Goals / Non-Goals

**Goals:**

- Each ruling and judged item of group C holds in the code, with a test that fails at `a7c8c87d8`
  and passes after, or, for a removal, with its consumers' tests passing on the form that replaces it.
- Each rule has one owner: one fallback in the encoder, one copy of an error, one containment of a
  hook failure, one capture rule, one declaration of the event names.

**Non-Goals:**

- The wording of the decision records, which `decision-record-amendments` amends after this Change;
  this Change changes only their links and paths to the files that move or leave.
- A failed compensation of `run_saga` is recorded as compensated today; no ruling covers it, and this
  Change leaves it.
- The fusion helpers of `runtime/effect.py` have no consumer outside their tests; they move with
  `Effect` unchanged, since no ruling or item covers them.

## Decisions

### 1. One encoder fallback with no address (U2)

`safe_encode` falls back for any `Exception` raised by its dispatch, and `SafeJSONEncoder.default`
returns `safe_encode(o)` without a guard of its own. The two fallbacks become one function: it returns
`<module.Qualname object>` when the type keeps `object.__repr__`, the object's own `repr` otherwise,
without the ` at 0x...` that CPython's built-in reprs end with (a function, a generator, a lock), and
`<Unrepresentable Name>` with the class's `__name__` when that `repr` raises any `Exception`, since a
local class's qualified name holds `<locals>`; the cycle marker drops its address. Alternatives:
widening each tuple keeps three tuples that must agree; a digest in place of the address is stable but
tells a reader nothing. A `repr` written by a user may still print an address in another form; the
encoder cannot see that, and the ruling binds the framework's own text.

### 2. Errors copy without their constructor (U6, item 21)

`with_context` and `with_code` share one private copy: it creates the instance with `__new__`, copies
the subclass attributes, and runs `Error.__init__` on the copy with the message, the code and the merged
context, so the bound of eight keys and the rebuild of `diagnostics` stay where they are. The limit
base passes its context to `Error.__init__` instead of assigning it. The base becomes the public
`ResourceLimitError` directly under `Error`, in `exceptions/runtime/limit.py`, which replaces the
private module; `ResolutionDepthExceededError`, `GraphSizeExceededError` and `CacheSizeExceededError`
take `DI-LIMIT-001`, `-002` and `-003` (decision 5). `ConfigError` takes `DI-CONFIG-001`, the next
code of the existing pattern; no source proposes another. Alternatives: a `replace` hook that each
subclass overrides repeats the copy in five classes; keeping the base under `ContractError` breaks
item 21. No package, example or guide catches `ContractError` or the private base, so no handler
changes.

### 3. Graph identifiers, statistics and keys (U8)

`to_mermaid` numbers the nodes in the order of their keys, `n0`, `n1` and so on, draws each edge by
those numbers and keeps each key's name as the node's label, so no two keys share an identifier.
`GraphStatistics.scope_distribution` holds a frozen `MapBackend`, the mapping that
`Error.context` already uses, and `to_dict` returns a plain copy, since two diagnostics payloads embed
it. `add_edge` passes both keys through `ensure_dep_key`. The JSON export calls `json.dumps` with
`indent=2` and `sort_keys=True`, which the orjson path already matched (item 2). Alternatives for the
identifier: an escape of every character that Mermaid does not allow is collision-free too, but it
made the 45-character key of the doctor snapshot a 69-character identifier; a digest suffix is
collision-free and unreadable.

### 4. Timeouts leave with the resilience patterns (U14, item 1)

The two fields, the two checks, the two errors with their module, and the two constants leave; the
nine patterns leave with `runtime/resilience.py`, the four helpers of `concurrency/asyncio.py`, the
`resilience` extra with its `tenacity` requirement, and the records of the core's optional registry
and of the package catalog; `uv.lock` keeps `tenacity`, which other locked packages require.
`attempt_async` leaves too: group B added it for `BatchExecutor.execute_one`, its only caller, and it
was never released. The tuning guide gains a short `asyncio.timeout` example where it pointed to
`with_timeout`, and the patterns page says to install `tenacity` where it said the extra brings it. The
nine are counted by reading, since no tracked source lists them: the five of `resilience.py` and the
four helpers; nothing else in the core is a resilience pattern.

### 5. A populated configuration refuses assignment (U15)

`BaseConfig.__setattr__` and `__delattr__` raise `AttributeError`, the built-in that a frozen
dataclass also raises, and `_populate` sets fields with `object.__setattr__`. Alternative: a flag set
after `_populate` would let a subclass's own `__init__` assign; no subclass in the packages or examples
does, and the ruling asks for immutability, not a window.

### 6. One containment of a hook failure (U16, item 22)

`hooks/core.py` gains `contained(action)`, a context manager that catches `Exception`, logs it once at
warning level with its traceback and the name of what failed, and lets every other `BaseException`
pass. `call_hook`, the sampler, `setup` and `teardown` run inside it, and so does `_emit_on_resolve`,
whose tuple leaves; `has_listeners` loses a guard that only pluggy's own call could trip. Manifest
validation at registration stays a refusal: any `Exception` from `manifest()` becomes `ContractError`,
as decision 4 keeps it. `HookEventBus.publish` emits and returns `Success(event)`: nothing that a
handler raises reaches it any more, and a framework failure never enters a Result (DR-0028). The
warning level is chosen because a contained failure means a plugin lost an event; debug would hide it
in a default configuration. After this Change the core logs in `contained` only, which is item 22's
rule. `on_resolve` stays: U16 brings its defect row in, so the ruling keeps the callback, even though
no package passes one after U22.

### 7. The hook manager of an injector (O6, items 3 and U22)

`AsyncInjector(config=None, hooks=None)` passes `hooks` to the `Injector` it wraps, and both classes
expose a read-only `hooks` property. The 27 reads and the two injector protocols use `hooks`; the
private `_hooks` property of `AsyncInjector` and its setter leave, and the six tests that set it pass
`hooks=` at construction. `get_global_hooks` and its state leave with its two callers:
`optional/hooks.py` with `optional_event` (U22) and `serde/hooks.py` with the `encode` hookspec and
`call_hook_collect`, whose only caller it was (item 3). The quick reference, the README of
`di-effect-observability` and the application patterns page register the plugin on the manager given
to the injector; the last also loses its sentence about the types for which an error event is emitted,
stale since group B.

### 8. One capture rule (items 20, 25 and 26)

`result/safe.py` gains `captured(exc, exceptions=None)`: with `exceptions` it tests membership; without,
it takes every `Exception` that is not a framework `Error`. `attempt(fn, /, *args, exceptions=None,
**kwargs)`, `safe`, `map_safe` and `flat_map_safe` catch `Exception` and re-raise what `captured`
refuses; `DEFAULT_SAFE_EXCEPTIONS` leaves. `SimpleObservable.subscribe` hands `on_error` what `captured`
takes. `run_saga` compensates the completed steps for any exception; it returns the outcome for a
captured one and re-raises any other after compensating, so a framework error or a cancellation still
undoes what was done. A compensation keeps its rule of today for a captured failure, and an uncaptured
one propagates. `transaction_scope`, in both binding modules, rolls back on any `BaseException` and
re-raises it. Alternatives: keeping a tuple fails the ruling, which names a rule that a tuple cannot
spell; compensating only captured exceptions leaves a saga half done after a framework error.

### 9. The event names are declared once (item 12)

`events/names.py` declares the ten names as constants: three for resolve, two for scope, two for
computations and three for plans. Every emit site and the two plugins that read names import them;
the manifests of the plugins build their event lists from them, and the metric names of the
OpenTelemetry plugin stay its own. The three plan events stay: the logging plugin of
`di-effect-observability` subscribes to `di.*` and logs each of them, which this design counts as a
reader. That reading was put to the owner on 2026-11-30 as the default answer; if the owner rules that
a wildcard is not a reader, each plan event gains a dedicated reader or leaves before this Change
lands. Alternative: an enumeration adds a type that every comparison must unwrap, with no reader that
needs one.

### 10. Type parameters and decorator signatures (item 6, U21)

`types.py` leaves; every generic and function declares its own parameters with the syntax of Python
3.12, variance inferred, in the eight modules whose twelve lines imported it, two of them in
`di-effect-data`, and in the twelve that declared classic `TypeVar`s. The signature-keeping
decorators are typed as `[**P, T]` and return `Callable[P, …]`: `safe` and `validated`, whose
decorator is a Protocol with an overload for an async function, which keeps returning an awaitable; the cache
decorators and builders of `runtime/cache.py`; `wraps`, `wraps_async_or_sync` and
`wraps_async_only`; `ContextBuilder.wrap` and `wrap_async`; `step` of `di-effect-data`; `timed` of
`di-effect-observability`; `wrap_consumer` and `wrap_async_consumer` of `di-effect-orchestration`; and
`Timer.__call__` of `di-effect-stdlib`. The `[**P]` form needs no import, so it cannot clash with the
marker class `ParamSpec` of `markers/spec.py`. `di.injectable`, `di.pure` and `policy_rule` change the
signature and stay as they are. The checker is the `types` session, which reads the package sources
only; so the evidence that a decorator keeps its parameters is a ty run over a scratch module that
applies each one, kept with the lane's evidence. A typing session over tests is not built for this
Change.

### 11. Configuration readers and serialization (items 2, 8, 9 and 11)

- Item 2: `interop/serialization.py` of `di-effect-stdlib` leaves whole, since `json_dumps` has no
  caller and `json_loads` adds nothing to `json.loads`, which accepts the same three input types; the
  JSON parser calls `json.loads`. The registry records and extras of orjson, msgpack and msgspec leave
  from both packages, with their test bindings.
- Item 8: `load_env_file_fallback` and its parser leave; the quant example and the service tests call
  `load_env_file`, which refuses with `ConfigError` when python-dotenv is absent, as it does today.
- Item 9: `parse_toml_mapping`, `load_toml_mapping`, `load_optional_toml_mapping` and the module's
  `tomllib` handle leave; each caller reads `tomllib.loads(path.read_text(encoding="utf-8"))`. The
  write side stays. A document with a byte-order mark is still refused, now as `TOMLDecodeError`, a
  `ValueError` like the error it replaces.
- Item 11: `config/env.py` of the core becomes `di_effect_stdlib.config.environ`, the module that
  reads the process environment, beside `config/env.py`, which casts what it reads; the two cannot be
  one module, because `config/_env_values.py` imports the reader and is imported by `env.py`.
  `config/parse.py` becomes `di_effect_stdlib.casting.parse`: its one consumer is
  `casting/converters.py`, and `config` imports `casting`, so placing it under `config` would make
  the two subpackages import each other. The intent of item 11, a core without configuration helpers,
  holds either way; the placement is this design's.

### 12. `Effect` and its laws (item 23, U24)

`runtime/effect.py` becomes `effect/core.py`, in the new subpackage `di_effect_core.effect`, and
`core-layers` names `di_effect_core.effect` as Layer 1. The five computation modules, four modules of
`di-effect-data`, one example, the core README and the pages that name the path follow. Two property
modules under `tests/property/di_effect_core/` state, for `Result.map` and `flat_map` and for
`Effect.pure`, `map`, `flat_map` and `alt`: functor identity and composition, the monad laws of left
and right identity and associativity, and associativity of `alt`; choice has no identity (U37).

## Who Relies On What Changes

- Hook containment. The emit sites are the resolvers of both paths, the scopes, the plan compiler, the
  plan executors, the plan cache and the asynchronous executor. None of them catches a handler's
  failure, so none changes. A cancellation is a `BaseException`, so the cancellation of sibling
  resolutions that group B added still reaches its waiters; `pytest.fail` inside a sampler raises a
  `BaseException` and still fails its test. Only tests expect a handler's exception to propagate; they
  change to expect the log line.
- Capture. `IO.from_callable` and the two `attempt` callers of `di-effect-stdlib` turn more exceptions
  into `Failure`; `cast_result`'s callers, `BaseConfig._populate` among them, report a `ConfigError`
  for an error that escaped before. A framework `Error` still propagates from all of them. The test of
  group B that pins the old rule for `attempt` inverts.
- Limit errors. No handler in the packages, examples or guides catches `ContractError` or the private
  base; the tuning guide's sentence that names the base changes.
- Hook manager. Every reader of `_hooks` is in the core and moves to `hooks`; `di-effect-test`'s
  fixture builds its injector with `hooks=` already.
- Moved modules. The importers of `di_effect_core.config`, `di_effect_core.types` and
  `di_effect_core.runtime.effect` are listed in the tasks; no package re-exports them, so no
  forwarding module stays.

## Files Shared With Groups D And E

- `di-effect-data`'s `pipeline/dsl/steps.py`: here U21 types `step` and item 23 changes an import;
  group D's O5 removes `sql_step` and `dolphindb_step`.
- `di-effect-data`'s `pipeline/spec/normalization.py` and `spec/core.py`: here the imports of items 6
  and 23; group D's items 14, 15 and 16.
- `di-effect-data`'s `runtime/context.py`: here item 6; group D names none.
- `di-effect-data`'s `io/runtime/execution/pipeline.py`: here the import of item 23; group D's local
  runners of O5.
- `di-effect-data`'s `metadata/registry/defaults.py`: here item 9; group D's U12 changes the same
  function.
- `ir/base.py` and `di-effect-data`'s `ir/storage/canonical.py`: U2 changes the text they receive and
  edits neither; group D's item 4 and U10 change them.
- `di-effect-orchestration`'s `stream/scope.py`: here U21; group D's broker bindings, which go to the
  owner first.
- The manifests of `di-effect-core` and `di-effect-stdlib`, and `uv.lock`: here the extras of items 1
  and 2, whose four distributions stay locked because other packages require them; group E's item
  18 derives the floors and rebuilds the lock.
- `CHANGELOG.md`: every unit and item here; groups D and E add theirs.

Group D starts from the commit where this Change lands and edits each shared file after it.

## Risks / Trade-offs

- [More capture] A program that relied on an `OSError` escaping `safe` now receives a `Failure`.
  → The changelog names the rule, and `exceptions=` narrows it per call.
- [Silent plugins] A broken handler no longer stops a resolve. → It logs a warning with its traceback
  on every failure, so the break stays visible.
- [Codes] A dashboard that groups errors by `DI-CONTRACT-001` loses the limit errors to three new
  codes. → The changelog names each code; 0.5.0 is the breaking release that carries it.
- [Size] The Change touches seven packages at once. → It lands as one commit after one whole proof;
  group D starts after it, so no two lanes edit a shared file.

## Migration Plan

Each removal and renamed path is named in the changelog's `Removed` and `Changed` sections of 0.5.0,
with the form that replaces it. No forwarding module or alias stays. If the owner tags 0.5.0 before
this Change lands, its removals move to the next breaking release, as the parent proposal states.

## Open Questions

- Whether the logging plugin's wildcard counts as a reader of the three plan events (decision 9 of
  this design). Until the owner answers, the design takes the answer that it does.
