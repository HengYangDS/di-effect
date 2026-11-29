# Proposal: Repair Errors, Hooks And Runtime Helpers

## Why

This is group C of the Change `ruling-and-code-repairs`, which leaves it as a Change of its own
(decision 21). It repairs the exceptions, hooks, encoder, graph, optional dependencies and runtime
helpers of `di-effect-core`, the configuration object and loaders of `di-effect-stdlib`, and the
signature-keeping decorators of four more packages, where the code breaks a ruling in force or where the
judgment of 2026-11-28 found a third form better than both the code and the record. Unit, finding,
decision and item numbers are those of the study `docs/research/ruling-and-code-differences.md` and its
pages. Each row was run again on 2026-11-30 at `dev` commit `a7c8c87d8`, and each still holds:

- `safe_encode` raises when an object's `__repr__` raises `ZeroDivisionError`, `OSError`,
  `AssertionError` or `IndexError`; `SafeJSONEncoder` turns the same object into a `TypeError`; and a
  plain object encodes to a different text in each process, because its text holds a memory address
  (U2).
- `with_context` raises `TypeError` on each limit error; a limit error keeps context keys past the
  bound of eight; `ConfigError` has no code; and the three limit errors report `DI-CONTRACT-001` and
  derive from a private base under `ContractError` (U6, item 21).
- `NameKey("cache.redis")` and `NameKey("cache_redis")` share one Mermaid identifier; a caller can
  assign into the statistics of a graph; `add_edge` accepts a raw string as a key (U8).
- With both timeout limits at 1 ms a factory that sleeps 50 ms resolves: nothing enforces them (U14).
- A populated configuration object accepts assignment (U15).
- A hook handler that raises `OSError`, `ZeroDivisionError` or `AssertionError` makes `resolve` raise;
  `HookEventBus.publish` returns a `Failure` that holds the handler's `OSError`; an `on_resolve`
  callback of `optional` that raises `OSError` escapes on the first attribute read (U16).
- A plugin registered on the global hook manager receives no event from an `Injector`, and
  `AsyncInjector` takes no hook manager (O6).
- `attempt` lets a plain `Exception` subclass through, so `run_saga` runs no compensation and
  `transaction_scope` closes its session without a rollback when a step or a body raises one (items 20,
  25 and 26).

The judgment of 2026-11-28 adds the rest of this group: the nine resilience patterns of the core leave
(item 1); the orjson, msgpack and msgspec helpers leave (item 2); the `encode` hook and the global hook
manager leave (item 3); the type-variable registry leaves (item 6); python-dotenv and `tomllib` replace
a hand-written parser and a read wrapper (items 8 and 9); `di_effect_core.config` folds into the
standard library package (item 11); the event names are declared once (item 12); the core logs only
what it contains (item 22, for the logging); and `Effect` moves into a subpackage of its own (item 23).
Decision 11 types the decorators (U21), decision 9 retires optional resolve telemetry (U22), and
decision 13 states the laws of Result and Effect as property tests (U24).

## What Changes

- The encoder never fails and writes no memory address: `safe_encode` falls back for any `Exception`,
  and its fallback names the type in place of the address (U2).
- `with_context` and `with_code` copy any framework error without calling its constructor; a limit
  error bounds its context like every other error; `ConfigError` reports `DI-CONFIG-001`; the three
  limit errors report `DI-LIMIT-001` to `DI-LIMIT-003` and derive from one public `ResourceLimitError`
  directly under `Error` (U6, item 21, decisions 5 and 6).
- The Mermaid export of the dependency graph numbers its nodes in key order, so two keys never share
  an identifier; its statistics hold a frozen mapping; `add_edge` refuses a key that is not a
  `DepKey` (U8).
- The two timeout limits of `ResourceLimits`, their two errors and their two constants leave, and the
  tuning guide shows `asyncio.timeout` in their place (U14, item 1, decision 6).
- A populated `BaseConfig` refuses assignment and deletion with `AttributeError` (U15).
- The hook manager contains every `Exception` that a handler, a sampler or a plugin's `setup` or
  `teardown` raises, logs it once at warning level with its traceback, and lets pass what is
  `BaseException` and not `Exception`; the `on_resolve` callback of `optional` follows the same rule;
  `HookEventBus.publish` returns its event (U16, decision 1, item 22).
- The signature-keeping decorators are typed with a parameter specification (U21, decision 11).
- `optional_with_hooks`, `optional_event` and the event `di.optional.resolve` leave (U22, decision 9).
- Property tests state the identity and composition laws of Result and Effect, and associativity for
  the choice of Effect (U24, decision 13).
- `AsyncInjector` takes `hooks=` as `Injector` does; both expose the manager as a read-only `hooks`
  property; two guide pages give a plugin the manager of the injector it observes (O6, decision 16).
- The nine resilience patterns leave the core with its `resilience` extra and `tenacity`; so does
  `attempt_async`, whose only caller was `BatchExecutor` (item 1).
- The orjson, msgpack and msgspec helpers, their extras and the orjson path of the graph's JSON export
  leave; JSON configuration files are read with `json` (item 2).
- `serde/hooks.py`, the `encode` hook, `call_hook_collect` and `get_global_hooks` leave (item 3).
- `types.py` leaves; each generic declares its parameters with the syntax of Python 3.12 (item 6).
- The fallback `.env` parser leaves; python-dotenv reads env files (item 8).
- The read side of the TOML wrapper leaves; its six callers read with `tomllib` (item 9).
- `di_effect_core.config` moves to `di_effect_stdlib.config.environ` and
  `di_effect_stdlib.casting.parse`, and the empty `di_effect_stdlib.serialization` leaves (item 11).
- One module, `di_effect_core.events.names`, declares the event names, and every emit site and the two
  observability plugins use it (item 12).
- Safe capture takes every `Exception` but the framework `Error` by default, and every capture
  function takes `exceptions` to narrow it; `DEFAULT_SAFE_EXCEPTIONS` leaves (item 20). `run_saga`
  compensates for every exception, and `transaction_scope` rolls back on every exception (items 25 and
  26).
- `Effect` moves to `di_effect_core.effect` (item 23).

Out of scope: the wording of the decision records, which the Change `decision-record-amendments`
amends after this Change lands, beyond their links and paths to the files that move or leave; the typed IR of the core, which group D removes; and the fusion helpers
that sit beside `Effect`, which move with it unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None: no accepted requirement names a part that this Change changes, so `skip_specs: true` applies.

## Impact

- Behaviour that a caller sees, all in `di-effect-core` unless named: the encoder's fallback text has
  no address; limit errors and `ConfigError` report new codes, and a handler that catches
  `ContractError` no longer catches a limit error; a Mermaid export numbers its nodes; the graph's
  statistics and `add_edge` refuse what they accepted; `ResourceLimits` loses two fields; a populated
  `BaseConfig` of `di-effect-stdlib` refuses assignment; a failing hook handler is logged in place of
  raising; `AsyncInjector` takes `hooks=`; `attempt`, `safe`, `map_safe` and `flat_map_safe` capture
  more, and `run_saga` of `di-effect-orchestration` and `transaction_scope` of `di-effect-adapters`
  compensate and roll back for every exception. Removed: the nine resilience patterns, `attempt_async`,
  the three serialization helpers and four extras, the `encode` hook, `get_global_hooks`,
  `optional_with_hooks`, `types.py`, `load_env_file_fallback`, the read side of the TOML wrapper,
  `di_effect_core.config`, `DEFAULT_SAFE_EXCEPTIONS` and the module path `di_effect_core.runtime.effect`.
  The changelog of the release that carries this Change names each.
- Files: the modules of `di-effect-core` and `di-effect-stdlib` that the design names; the decorators
  of `di-effect-data`, `di-effect-observability`, `di-effect-orchestration` and `di-effect-stdlib`;
  the importers in `di-effect-adapters`, `di-effect-cli`, `di-effect-data` and
  `di-effect-orchestration`; two manifests and `uv.lock`; the import contract `core-layers`; one example
  module and the guide pages that the design names; the links and paths of nineteen decision-record
  pages to the files that move or leave, and the `current_owner` of DR-0009, which becomes the Ruff
  configuration; the proposals of `ruling-and-code-repairs` and `decision-record-amendments`, amended
  in a commit of their own.
- Shared with groups D and E: the design names each file that this group and another change.
