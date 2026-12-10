---
subject: di-effect:decision:dr-0005
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/scope/context.py
    - ../../packages/di-effect-core/src/di_effect_core/scope/manager.py
    - ../../packages/di-effect-core/src/di_effect_core/scope/runtime/teardown.py
decision_id: DR-0005
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-12-10
record_reviewed: 2026-12-10
---

# DR-0005: Scope Lifecycle Abstraction

## Context

Different dependencies need different lifetimes: a singleton for a shared service, a transient for a
stateless component, and a request-bound instance for per-request state. A single Scope abstraction
keeps lifetime rules consistent, thread-safe and predictable across the framework.

The record defines the core Scope lifecycle abstraction for
[di-effect-core](../../packages/di-effect-core/README.md). User-defined lifecycles are out of scope.
Scope governs object lifetime and isolation without constraining user data structures.

The core question is how the framework should manage dependency lifecycles while supporting both
global sharing and request isolation.

Two invariants hold:

- Lifecycle consistency: each dependency follows a declared scope.
- Isolation: a request scope does not leak across concurrent executions.

The functional requirements are these:

- Singleton, Transient, Request and Session scopes.
- Predictable cleanup and resource release.
- Compatibility with async context propagation.
- Scope binds to a specific registry version, and switching versions requires a new Scope or an
  explicit reset.
- Scope storage uses MapBackend with copy-on-write for safe concurrent reads.
- Request scope has an explicit enter and exit, so a context cannot leak.
- Session scope has explicit enter and exit and a `clear_session` reset for a tenant or user
  lifecycle change.
- Lifecycle cleanup: a provider declares its teardown, and the scope runs it on exit.

Four assumptions frame the design:

- Scopes are process-local and are not shared across processes or hosts.
- Request scope aligns to async task boundaries through context variables.
- Session scope aligns to a tenant or user lifecycle and may span several requests.
- A scope version mismatch is a framework error.

Three things are non-goals: distributed scope, implicit cleanup (a teardown is declared by its
provider), and a global scope mutation that bypasses ScopeManager.

The record sets no performance budget of its own. Targets are centralized in the
[benchmark guide](../guides/perf/benchmarks.md), and this record names which budgets apply.

The constraints are these:

- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. Every package
  manifest declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs
  the tests on the three interpreters.
- Request scope uses the standard-library `contextvars`. The retired compatibility-lane backport
  notes remain in [DR-0008](dr-0008-backports-integration.md) as history.
- Typing names come from the standard library. Runtime backport wrappers are retired, and a future
  typing backport needs a new governed Python portability contract
  ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use `attrs.frozen`, never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the convention.
- Core data structures follow [DR-0001](dr-0001-immutability.md), and MapBackend selection and
  semantics follow [DR-0029](dr-0029-mapbackend-strategy.md).
- Scope write paths follow [DR-0012](dr-0012-thread-safety.md).
- Mature packages are preferred, the standard library first, and no bespoke context stack is
  written. The package manifest owns the dependency ranges and versions.

## Decision

ScopeManager manages four scopes with explicit semantics:

| Scope     | Lifetime              | Typical use            | Mechanism               |
| --------- | --------------------- | ---------------------- | ----------------------- |
| Singleton | Process-wide          | Shared config, clients | Process cache plus lock |
| Transient | Per resolve           | Stateless services     | No caching              |
| Request   | Per request or task   | Context-bound services | contextvars isolation   |
| Session   | Per tenant or session | User or tenant state   | Session context         |

The rules that go with the table:

- Scope is version-bound. A version change requires a new Scope or an explicit reset, which keeps
  mixed-version instances away.
- A version change retires the singleton cache the old version held and closes it when the
  outermost transition ends, the newest retired scope first. A transition that retires several
  scopes closes every one of them and reports their failures by the rule of one scope's teardown,
  so an interrupt in the oldest scope still leaves as itself, with the rest in its context chain.
- Scope storage uses MapBackend ([DR-0029](dr-0029-mapbackend-strategy.md)) and replaces the
  internal map on a write, so writes are copy-on-write.
- Request scope is managed through context-manager APIs that reset the request context variable on
  exit.
- Session scope mirrors the request semantics, with an explicit enter and exit and a
  `clear_session()` reset for a tenant lifecycle change. A session is bound explicitly through its
  session token, the handle for sharing it across threads: `bind_session` sets the token's session
  in the context of its caller, whichever thread that is.
- A provider declares its teardown, as a generator or a `contextlib.contextmanager` function that
  yields the instance. Each scope holds one `ExitStack` and, on exit, runs every teardown that it
  entered in reverse order of creation; one failure is raised as it is, and several as one
  `ExceptionGroup`, each with its own traceback. A `BaseException` that a teardown raises, such as
  `KeyboardInterrupt`, leaves as itself once every other teardown of the scope has run: the last
  one when several do, even when an ordinary failure is raised after it. The earlier ones and then the
  failures follow it in its context chain, which ends at the exception the caller was handling,
  left as it was.
- Lifecycle methods are a separate rule: a created instance's `__post_init__` runs when the
  injector creates it, and the injector's `shutdown` calls `__pre_destroy__` on each singleton that
  defines it.

A singleton is chosen for a shared, long-lived dependency. A transient serves a stateless service.
A request or task resource takes Request scope. Tenant or user session data takes Session scope.

Two derivations follow from the invariants. Lifecycle consistency produces the Singleton, Transient
and Request scopes. The isolation invariant makes Request scope use the Python 3.12 standard-library
`contextvars`.

ScopeManager is the only access point to scoped instances. User code never manipulates scope
storage directly. That is the isolation mechanism of the design.

The record also compares a unified ScopeManager with separate scope classes. The unified manager
wins because it offers a single entry point and one set of lifecycle rules; its cost is that scope
semantics need clear documentation.

## Alternatives Rejected

The record rejects two alternatives and records one comparison of design shapes:

| Option                 | Assessment                 | Outcome     |
| ---------------------- | -------------------------- | ----------- |
| Separate scope classes | More moving parts          | Not adopted |
| Decorator-based scope  | Hard to switch dynamically | Not adopted |

Separate scope classes are also the shape the rationale compares: they give explicit separation at
the cost of higher complexity and switching overhead. The record gives no further reason for
rejecting the decorator form.

## Consequences and Boundary

The decision has two advantages:

- Clarity: lifecycle rules are explicit and testable.
- Isolation: request data does not leak across concurrent runs.

It carries three risks:

| Risk                  | Impact                                 | Level  | Mitigation                           |
| --------------------- | -------------------------------------- | ------ | ------------------------------------ |
| Scope context leakage | Request or session state crosses tasks | Medium | Context token reset on scope exit    |
| Misused scope         | Resource leaks                         | Medium | Declared teardowns and documentation |
| Version mixing        | Inconsistent instances                 | Medium | Scope version binding and reset API  |

The boundary of the record:

- ScopeManager is the only access point. The record does not constrain user data structures.
- Resource disposal is explicit. There is no implicit cleanup, no distributed scope and no global
  override that bypasses ScopeManager.
- A scope version mismatch is a framework error, not a recovered state.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the targets.

## Evidence and Revisit

The code owns the lifecycle. `ScopeManager` in
[`scope/manager.py`](../../packages/di-effect-core/src/di_effect_core/scope/manager.py) dispatches a
resolve by the registered `Scope`: a singleton comes from a MapBackend cache under a lock, a
transient is created on every resolve, and a request or session instance is stored in a frozen
`ScopeContext` reached through `contextvars`. `ScopeContext` in
[`scope/context.py`](../../packages/di-effect-core/src/di_effect_core/scope/context.py) holds the
copy-on-write instance map and the registry-version binding and exposes `bind_version`.
`ScopeTeardown` in
[`scope/runtime/teardown.py`](../../packages/di-effect-core/src/di_effect_core/scope/runtime/teardown.py)
holds the `ExitStack` of one scope and exits only what it entered.

Checked on 2026-11-15, and for the teardowns, the session reset and the shutdown on 2026-12-01, the
code stands against the decision as follows:

- A probe shows one instance for two singleton resolves, two distinct instances for two transient
  resolves, and one shared instance for two resolves inside one request scope.
- The same probe shows that the request and session contexts read `None` after the context manager
  exits.
- `teardown_form` in `injector/resolve_ops/factory.py` turns a generator provider into a declared
  teardown. A transient provider with a teardown is refused with `ValueError`, and an asynchronous
  generator provider with `TypeError`, because a scope ends synchronously.
- Request scope outside any entered scope raises `InvalidScopeError` with the message that names
  `enter_scope`. `ScopeManager.release()` makes every later resolve raise `ContractError`.
- `ScopeContext.bind_version` raises `ContractError` for a second, different registry version and
  returns the same context for the same version.
- `shutdown` in
  [`injector/services/sync/scopes.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/sync/scopes.py)
  calls `__pre_destroy__` on each singleton that defines it, turns an `AttributeError`,
  `RuntimeError`, `TypeError` or `ValueError` from it into a `ContractError`, and then releases the
  scope manager; `AsyncInjector.shutdown` delegates to it.
- The session reset method is `clear_session`. It resets the session to an empty context, then
  runs the teardowns that the session entered.
- The record names `contextvars` as the request-scope mechanism. The code keeps the request and
  session contexts in module-level `contextvars.ContextVar` objects in
  `scope/runtime/active.py`, so the statement holds.

The record's original appendix held two prototype sketches: a `ScopeManager` with a `_version_id`
counter, an explicit `Lock`, `SessionToken` and `_SessionState` classes, and a pair of
`contextmanager` helpers named `request_scope` and `session_scope`. The kept code differs: the
manager takes a registry when one is given and binds an exact `RegistryVersion`, and without one it
runs alone; the session token wraps a `SessionScopeBinding` from `scope/runtime/session.py`; and the
request and session helpers are the
static methods `enter_scope` and `enter_session` of `ScopeManager`, not module-level functions. The
sketches were illustrative, and the names they use for the scope internals are not the kept names,
so they were dropped; the architecture diagram moved to the
[appendix](dr-0005-scope-abstraction/appendix.md).

Related records: [DR-0001](dr-0001-immutability.md) for core data structure immutability,
[DR-0008](dr-0008-backports-integration.md) for the retired runtime-backport boundary,
[DR-0012](dr-0012-thread-safety.md) for the thread-safety strategy,
[DR-0029](dr-0029-mapbackend-strategy.md) for the MapBackend strategy and
[DR-0032](dr-0032-python-portability-boundary.md) for the Python portability boundary.

Revisit if a request or session exit leaves a context token or an owned resource live, or if a
Scope admits instances bound to different registry versions.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class     | Change                                                                      |
| ------- | ---------- | --------- | --------------------------------------------------------------------------- |
| 2.6     | 2026-12-10 | Amended   | A version transition closes its retired scopes by one scope's teardown rule |
| 2.5     | 2026-12-09 | Amended   | A teardown's BaseException leaves as itself, the rest as its context        |
| 2.4     | 2026-12-01 | Amended   | A provider declares its teardown; one exit stack per scope; ExceptionGroup  |
| 2.3     | 2026-02-19 | Clarified | Document session tokens for explicit propagation                            |
| 2.2     | 2026-01-26 | Amended   | Centralize ADR budget targets in the benchmark spec                         |
| 1.0     | 2026-01-21 | Accepted  | Initial scope model                                                         |
