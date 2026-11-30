---
subject: di-effect:decision:dr-0016
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/injector/global_cache.py
    - ../../packages/di-effect-core/src/di_effect_core/injector/config.py
decision_id: DR-0016
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0016: Cross-Injector Global Cache Strategy

## Context

Some resources are expensive to create and can be shared across injectors within one process. A
global cache can lower that overhead while the default isolation of each injector stays intact.

The core question is whether the framework provides an optional global cache that reuses resources
across injectors. Two invariants shape the answer:

- Isolation by default: no implicit global sharing.
- Explicit opt-in: using the global cache is a conscious decision.

The record requires seven properties: optional activation; thread-safe access; an explicit
lifecycle and cleanup; version-aware keys, so a cache does not mix registry or graph versions;
cachetools for LRU and TTL policies when the cache is enabled; a low-cardinality key structure for
observability and debugging; and a scoped cache that stays the default per scope, with the global
cache as a separate opt-in layer.

The record rests on three assumptions: the cache lives within one process; users enable it for
known shareable resources; and the registry and graph versions are always available for the keys.
It excludes three things: a distributed cache across processes or hosts; implicit sharing; and
using cache entries as a persistence layer. It sets no performance budget of its own; the
[benchmark guide](../guides/perf/benchmarks.md) holds the targets.

The owners of the surrounding constraints are:

- The scope abstraction and the per-scope cache: [DR-0005](dr-0005-scope-abstraction.md).
- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. The
  [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
  Typing comes from the standard library, and a backport needs
  [DR-0032](dr-0032-python-portability-boundary.md).
- `cachetools` is a declared dependency of the core, and version ranges belong to the package
  manifests. Simple value objects use attrs, never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) states the conventions. Compatibility and dependency
  policy are referenced here, not duplicated.

## Decision

The framework provides an optional `GlobalCache` in
[`injector/global_cache.py`](../../packages/di-effect-core/src/di_effect_core/injector/global_cache.py).
It is disabled by default: the injector configuration carries `use_global_cache`, and an injector
creates the cache only when that flag is set.

Four rules follow:

- The cache is process-local. It shares nothing across processes.
- Cache keys must include version identifiers, to avoid instances of mixed versions.
- The cache serves transient providers only: `register_cached` registers its provider with
  transient scope, and a key holds no scope. A provider of another scope would join through
  `register_cached`, with that scope's identity added to the key.
- The per-scope cache is always in use. `GlobalCache` is an optional overlay, not a replacement.

The hybrid form of the two caches is optional and belongs in adapter space, in
[`di-effect-adapters`](../../packages/di-effect-adapters/README.md), not in the core. Enable the
global cache only for shared, expensive resources, and leave default injector behavior unchanged.
The derivation runs from the invariants to the design: isolation by default makes the cache opt-in,
and lifecycle safety asks for explicit cleanup.

The [appendix](dr-0016-global-cache/appendix.md) holds the boundary diagram and two sketches.

## Alternatives Rejected

The record weighed two other forms and adopted neither:

| Option               | In its favor                           | Why it was rejected           |
| -------------------- | -------------------------------------- | ----------------------------- |
| Always global        | The record states nothing in its favor | Breaks isolation              |
| A user-managed cache | The record states nothing in its favor | Boilerplate and inconsistency |

A cache per injector has the strength of clear isolation, and its cost is duplication of resources
across injectors. The optional global cache reuses expensive resources when a user asks for it, and
it requires explicit cleanup to avoid leaks.

## Consequences and Boundary

The decision has two advantages: it reduces duplicate resource creation, and the opt-in keeps
default isolation. It carries one risk:

| Risk            | Impact             | Level  | Mitigation                      |
| --------------- | ------------------ | ------ | ------------------------------- |
| Lifecycle leaks | Resource retention | Medium | Explicit close and cleanup APIs |

The boundary of the record:

- It defines optional cross-injector caching; the default isolation of each injector stays as it
  is, and it applies to [di-effect-core](../../packages/di-effect-core/README.md).
- The cache is opt-in and process-local. No cross-process sharing exists.
- Cache entries are not state. They do not persist.

## Evidence and Revisit

The kept owners of these facts are:

- The cache:
  [`injector/global_cache.py`](../../packages/di-effect-core/src/di_effect_core/injector/global_cache.py).
  `GlobalCache` wraps a `TTLCache` behind one lock, and it offers `get`, `set` and `clear`.
- The switch and the size limits:
  [`injector/config.py`](../../packages/di-effect-core/src/di_effect_core/injector/config.py)
  declares `use_global_cache`, `cache_maxsize` and `cache_ttl`. The injector creates the cache in
  its constructor when the flag is set, and a second configuration raises `ContractError`.
- The key shape:
  [`injector/services/sync/registration.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/sync/registration.py)
  builds each key from the registry version, the graph version, the dependency key and an optional
  custom key.

Checked on 2026-11-15 against the lane source with Python 3.12.16, the code stands against the
decision as follows:

- A default injector holds no global cache, and `register_cached` refuses with `ContractError`
  until the flag is set.
- The two caches use cachetools as the record asks. `GlobalCache` wraps a `TTLCache`, and the plan
  cache wraps an `LRUCache`.
- An injector built with the flag gets one `GlobalCache`. The cache stores and returns a value and
  a clear leaves the miss sentinel.
- `GlobalCache` refuses a non-positive maxsize or TTL with `ValueError`.
- The process-wide cache is a singleton: the same configuration returns the same instance, a
  different configuration raises `ContractError`, and `clear_global_cache` resets it so a new
  configuration applies.

Tests: [`test_asyncio.py`](../../tests/unit/di_effect_core/injector/test_asyncio.py) and the
fixture in [`conftest.py`](../../tests/unit/di_effect_core/conftest.py), which resets the global
cache around each test.

Related records: [DR-0005](dr-0005-scope-abstraction.md) for the scope abstraction and
[DR-0013](dr-0013-progressive-compilation.md) for progressive compilation.

Revisit if cross-injector sharing leaks a scoped value, keys omit a required version, a scoped
provider needs the global cache, or a proposed cache requires cross-process sharing.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P2. The record
changed as follows:

| Version | Date       | Class   | Change                                                 |
| ------- | ---------- | ------- | ------------------------------------------------------ |
| 2.3     | 2026-12-01 | Amended | Serve transient providers only; the key holds no scope |
| 2.2     | 2026-01-26 | Amended | Centralize ADR budget targets in BENCHMARK_SPEC        |
| 1.0     | 2026-01-21 | Amended | Global cache proposal                                  |
