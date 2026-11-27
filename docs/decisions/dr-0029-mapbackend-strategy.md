---
subject: di-effect:decision:dr-0029
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
decision_id: DR-0029
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-10-14
record_reviewed: 2026-11-15
---

# DR-0029: MapBackend Strategy and Diagnostics

## Context

Core data structures use a map abstraction for high-frequency lookup and update. Enterprise
environments need a fast backend when one is available and a deterministic fallback when a C
extension is not.

A single MapBackend policy avoids drift, keeps the semantics consistent, and enables diagnostics
that detect backend differences across nodes.

The record defines MapBackend selection, semantics and diagnostics. The compatibility boundary is in
[DR-0032](dr-0032-python-portability-boundary.md), and immutability and version semantics are in
[DR-0001](dr-0001-immutability.md). Dependency ranges and extras belong to the package manifest, and
this record references them.

The core question is how di-effect-core selects and governs MapBackend implementations while
keeping stable semantics and diagnostics across environments.

Two invariants hold:

- Map operations behave the same across backends.
- Backend selection is deterministic and process-wide.

The functional requirements are these:

- Select a fast backend automatically when it is available, and fall back safely when it is not.
- Keep the map semantics consistent across backends.
- Expose backend selection diagnostics for observability.
- Keep the selection logic minimal and cached.

Two assumptions hold: `immutables.Map` is available when the `immutables` extra is installed with a
compatible wheel, and the pyrsistent-backed fallback is always available as a core dependency.

Three things are non-goals: cross-process backend synchronization, runtime hot-swapping of a
backend, and exposing backend-specific APIs to user code.

The record sets no performance budget of its own. Targets are centralized in the
[benchmark guide](../guides/perf/benchmarks.md), and this record names which budgets apply.

The constraints are these:

- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. Every package
  manifest declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs
  the tests on the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired, and a future
  typing backport needs a new governed Python portability contract
  ([DR-0032](dr-0032-python-portability-boundary.md)).
- `pyrsistent` is a core dependency and `immutables` is the optional extra of the same name, both
  declared in the core package manifest.
- Selection lives in `di_effect_core.runtime.maps.backend`
  ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use `attrs.frozen`, never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the convention.
- Mature packages are preferred over bespoke frameworks, and the package manifest owns the
  dependency ranges and versions.

## Decision

MapBackend is a unified interface with automatic selection: the `immutables` fast path, the
`pyrsistent` fallback, and a strict semantics contract.

The selection logic lives in
[`runtime/maps/backend.py`](../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py),
and core code imports the selector directly from that module.

The design guarantees the invariants as follows:

| Invariant            | How the design guarantees it                                                                        |
| -------------------- | --------------------------------------------------------------------------------------------------- |
| Stable semantics     | One shared contract plus parity tests (see the [appendix](dr-0029-mapbackend-strategy/appendix.md)) |
| Deterministic choice | The selection is cached per process                                                                 |

Each component maps to one structure:

| Component      | Data structure                  | Reason                                    |
| -------------- | ------------------------------- | ----------------------------------------- |
| MapBackend API | Protocol plus mapping interface | Consistent map semantics across backends  |
| Fast path      | `immutables.Map`                | A high-performance hash array mapped trie |
| Fallback       | pyrsistent-backed MapBackend    | A pure-Python deterministic fallback      |
| Diagnostics    | MapBackend metadata payload     | Detects backend drift across nodes        |

The semantics contract is short:

- `get(key, default)` returns the default when the key is missing, and `__getitem__` raises
  `KeyError`.
- `set` and `update` return a new backend instance and leave the original unchanged.
- Iteration order is not guaranteed, and `to_dict()` returns a shallow copy.

The full contract and its parity assertions are in the
[appendix](dr-0029-mapbackend-strategy/appendix.md).

The dual-path design trades parity tests and explicit selection wiring for performance where the C
extension exists and a safe fallback where it does not. A single-backend design would be simpler to
test, but C-extension availability makes it unreliable across environments.

Three rules govern use:

- Create every core map through `map_backend()`, and never instantiate a backend class directly.
- Do not rely on iteration order. Sort when the output must be deterministic.
- Pin a backend explicitly with `select_map_backend()` and pass the selection to `map_backend()` or
  `map_backend_info()`. There is no global selection.

The derivation follows the invariants: deterministic choice leads to an explicit selection per
injector or call, and semantics parity leads to the shared contract with property tests.

Core code depends on the canonical selector, and the backend choice stays inside
`di_effect_core.runtime.maps.backend`. That is the isolation mechanism of the design.

## Alternatives Rejected

The record rejects three alternatives:

| Option             | Assessment                    | Outcome     |
| ------------------ | ----------------------------- | ----------- |
| Always pyrsistent  | Slower hot-path performance   | Not adopted |
| Always immutables  | C-extension availability risk | Not adopted |
| Custom map backend | Higher maintenance cost       | Not adopted |

Each reason follows from a property the selected design keeps: the fast path where performance
matters, portability where a C extension is missing, and one maintained backend pair instead of a
bespoke implementation.

## Consequences and Boundary

The decision has three advantages:

- Performance: the fast path is used when it is available.
- Portability: a safe fallback serves an environment without C extensions.
- Observability: backend diagnostics detect drift across nodes.

It carries three risks:

| Risk                       | Impact                                      | Level  | Mitigation                              |
| -------------------------- | ------------------------------------------- | ------ | --------------------------------------- |
| C extension unavailable    | Fast path unavailable or slower performance | High   | Automatic fallback and wheel validation |
| Semantic drift             | Inconsistent behavior                       | Medium | Parity and property tests               |
| Backend drift across nodes | Performance variance                        | Medium | Diagnostics payload and startup logs    |

The record sets acceptance conditions for the implementation stage:

1. Automatic selection is cached and deterministic.
1. Parity tests cover the MapBackend semantics.
1. The diagnostics payload is exposed in observability hooks.

The compatibility strategy is the dual path:

- The fast path is `immutables.Map` when the extra is installed.
- The fallback is the pyrsistent-backed MapBackend when the C extension is not available.
- `pyrsistent` and `pyrsistent.typing` are both required, and a missing one is a hard error with an
  explicit `ImportError` that names the requirement.
- The interface is the `MapBackend` protocol with one set of semantics.
- Selection happens per call, and an explicit selection is passed in to avoid global state.
- The selector lives in `di_effect_core.runtime.maps.backend`, and callers import that owner.

The boundary of the record:

- The interface stays minimal and the selection stays centralized, which keeps a backend choice out
  of every call site.
- Backend-specific APIs stay out of user code, and hot-swapping a backend at run time is a non-goal.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the targets.

## Evidence and Revisit

The code owns the contract. `MapBackend` in
[`runtime/maps/backend.py`](../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py)
is the protocol, `_MapBackend` is its single implementation over whichever persistent map the
selector yields, and `_select_backend` decides between the `immutables` factory and the
`pyrsistent.pmap` factory. `MapBackendSelection` is a frozen value object over a factory and its
metadata, and `map_backend`, `map_backend_info` and `select_map_backend` are the public entry
points. The tests are in
[`test_map_backend.py`](../../tests/unit/di_effect_core/test_map_backend.py).

Checked on 2026-11-15, the code stands against the decision as follows:

- A probe over the pyrsistent backend confirms the whole semantics contract: a default on a missing
  `get`, `KeyError` from `__getitem__`, a new instance from `set` and `update` with the original
  unchanged, `KeyError` from `delete` on a missing key, a shallow `to_dict` copy, and keys from
  iteration.
- The selection is cached: `_select_backend` is an `lru_cache` of size three, one entry per mode.
  In an environment without `immutables`, `map_backend_info(mode="auto")` reports
  `selected: pyrsistent`, and `mode="immutables"` raises `ImportError` that names the requirement.
  A mode outside the three raises `ValueError`.
- `select_map_backend("pyrsistent")` and a second call return equal selections, and
  `map_backend(selection=...)` builds through the selection's factory.
- The diagnostics payload exists and reaches the observability hooks: `map_backend_info()` returns
  mode, selected backend and version, and `hooks/core.py` puts it under `backend.map`.
- The test module covers parity of the semantics, the explicit modes, the invalid mode, the
  fallback when `immutables` is missing, and the absence of a global backend mutation shell. The
  `immutables` parity run is marked as requiring the optional package, and `immutables` is not
  installed in the probe environment, so the fast path itself was not probed. Its parity claims are
  covered by the test module when the extra is installed.
- The fail-fast rule names `pyrsistent` and `pyrsistent.typing`. The kept code imports `pyrsistent`
  itself and never `pyrsistent.typing`; the test
  `test_map_backend_import_without_pyrsistent_typing` fixes that the module imports without the
  typing surface. The rule holds for `pyrsistent` and not for its typing companion. The check
  that required the typing surface was removed from the map backend on 2026-04-13, in commit
  `5c29e8a22`, when the module lived in the compatibility package; the last import of that surface
  left the packages on 2026-05-11, in commit `121a90ac8`. The record was not amended then. The
  ruling stands here as written and `decision_changed` stays at 2026-10-14; whether the ruling or
  the code yields is not decided in this record.

The record's original appendix held the selection sketch, with a `_BACKEND_FACTORY` global pair, a
`MapBackendSelection` type used before its import, and a `map_backend` that did not return an
existing backend unchanged. It also held the semantics contract, the diagnostics payload, and a
performance table measured on a Windows workstation in a retired runtime. The sketch was false of
the code in those details and was dropped, and the record keeps the contract and the parity
assertions on the [appendix](dr-0029-mapbackend-strategy/appendix.md) page. The appendix keeps what
the performance table found, not its numbers, which are historical and were not re-measured, because
`immutables` is not installed in the probe environment.

Related records: [DR-0001](dr-0001-immutability.md) for immutability,
[DR-0011](dr-0011-observability-strategy.md) for observability,
[DR-0012](dr-0012-thread-safety.md) for thread safety,
[DR-0027](dr-0027-hook-contracts.md) for hook contracts and the event taxonomy, and
[DR-0032](dr-0032-python-portability-boundary.md) for the Python portability boundary.

Revisit if the `immutables` and `pyrsistent` implementations disagree on a required mapping
operation or on identity semantics, or if automatic selection stops meeting the fallback contract.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class    | Change                                                           |
| ------- | ---------- | -------- | ---------------------------------------------------------------- |
| 1.7     | 2026-10-14 | Amended  | Align selection and diagnostics authority with the source owner  |
| 1.6     | 2026-03-01 | Amended  | Move appendix content to the appendix and add a contract summary |
| 1.5     | 2026-03-01 | Amended  | Add explicit backend selection and reset helpers                 |
| 1.4     | 2026-02-13 | Amended  | Require the pyrsistent typing surface and fail fast              |
| 1.3     | 2026-01-28 | Amended  | Rename the portability module to map_backend                     |
| 1.2     | 2026-01-26 | Amended  | Remove the core re-export requirement                            |
| 1.1     | 2026-01-26 | Amended  | Add the Python-portability boundary owner and a re-export        |
| 1.0     | 2026-01-26 | Accepted | Initial version                                                  |
