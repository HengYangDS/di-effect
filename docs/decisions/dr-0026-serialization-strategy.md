---
subject: di-effect:decision:dr-0026
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/serde/core.py
decision_id: DR-0026
decision_status: accepted
owner: architecture-committee
date: 2026-01-24
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0026: Serde Serialization Strategy

## Context

The serde module provides a safe encoder and JSON integration for logging, diagnostics and
best-effort API responses. It handles core Python types, collections with cycle detection,
structured exceptions and optional scientific types, and it supports hook-based encoders through an
opt-in wrapper without changing the core logic.

Requests to adopt marshmallow or a similar library need a clear boundary. Schema-driven
serialization and validation are valuable for API contracts, but they introduce dependencies,
require explicit schemas and move the module away from its contract: safe, dependency-robust and
exception-free.

The core favors dependency-robust choices. Serde keeps a safe standard-library-first default and
uses optional adapters for schema-oriented or performance-oriented libraries.

The question is what serialization strategy serde adopts, and how third-party serializers
(marshmallow, Pydantic, cattrs, msgspec, orjson, ujson, rapidjson, jsonpickle) integrate without
violating the core guarantees. Three invariants shape the answer:

- Safe encoding: encoding must not raise in a logging or diagnostics path.
- Deterministic output: equivalent inputs produce stable output, under explicit truncation rules. The
  guarantee holds for the value kinds the encoder knows; see Evidence and Revisit for the two
  paths where it does not.
- Dependency-robust core: core serde stays safe and deterministic without a schema or C-extension
  dependency. Adapters may use one.

The record also requires five properties:

- JSON-safe output for primitives, collections, temporal types, enums, UUIDs, decimals and
  exceptions.
- Cycle detection for collections and exception chains.
- Extensibility through opt-in hook-based encoders or registries.
- Optional integration with external libraries, lazily and explicitly.
- A thread-safe registry and cache.

It rests on two assumptions:

- The primary use case is logging, diagnostics and telemetry, not schema-bound API contracts.
- Downstream services adopt schema validation frameworks independently.

The record sets these constraints of its own:

- The core stays standard-library first, and optional adapters are explicit and lazy.
- Reuse mature packages and write no bespoke framework.
- Exception-free, deterministic and dependency-robust encoding belongs to
  [`serde/core.py`](../../packages/di-effect-core/src/di_effect_core/serde/core.py).
- Optional dependency handling is lazy and explicit through
  [`optional/core.py`](../../packages/di-effect-core/src/di_effect_core/optional/core.py)
  ([DR-0025](dr-0025-optional-dependencies.md)).
- Hook failures must not raise ([DR-0011](dr-0011-observability-strategy.md)).

Other owners set the remaining constraints, and this record refers to them without restating them:

- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. The
  [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)), and a typing backport may return only after a new
  ruling on Python portability ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never
  dataclasses. [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- The package manifests own the dependency ranges and the extras.

The boundary of the record:

- It defines the serialization strategy of the serde module, including the evaluation of
  third-party serializers. It defines no API schema validation and no network payload contract.
- Its scope is the serde module of [di-effect-core](../../packages/di-effect-core/README.md).
- No full schema validation and no round-trip serialization of arbitrary objects.
- No binary format and no cross-language schema interoperability.
- No automatic dependency installation and no network resolution.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

## Decision

The internal safe encoder and the JSON integration are the core serialization path. A third-party
serializer is not part of the core, and application code calls it. Marshmallow and similar schema
frameworks are not core dependencies.

Each invariant has one guarantee:

| Invariant              | Guarantee                                     |
| ---------------------- | --------------------------------------------- |
| Safe encoding          | A hook-free core with fallback encoding paths |
| Deterministic output   | Stable encoding rules and explicit truncation |
| Dependency-robust core | The base path needs no optional serializer    |

Each component has one structure and one purpose:

| Component                            | Structure | Purpose                                       |
| ------------------------------------ | --------- | --------------------------------------------- |
| `safe_encode` in `serde/core.py`     | Function  | Safe best-effort encoder for logs             |
| `SafeJSONEncoder` in `serde/core.py` | Class     | JSON integration through the standard library |

Each invariant also leads to one part of the design:

- Safe encoding: `safe_encode` does not raise, and a failure returns a safe string.
- Deterministic output: cycle detection, truncation rules and stable ordering in the core encoders.
- Dependency-robust core: standard-library `json` by default, with schema libraries as optional
  adapters.

Schema frameworks are evaluated as optional adapters, never as core. Serialization uses the
standard-library `json` module only.

The selected form is safe for logging, deterministic, dependency-robust and extensible. It costs
schema capability: it is not a full schema validation system, and its output is best-effort.

Use `safe_encode` for logging, diagnostics and exception serialization. Use marshmallow or Pydantic
in application code where strict API schemas are required, and cattrs for attrs-based structured
internal payloads. Schema validation stays outside the core.

## Alternatives Rejected

The record weighed five other forms as the core and adopted none.

| Option                                        | In its favor                                                  | Why it was rejected                                                                                                              |
| --------------------------------------------- | ------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Marshmallow as core                           | Explicit schema validation and serialization contracts        | It requires schema definitions, adds dependency surface and does not suit arbitrary objects or log-safe encoding                 |
| Pydantic as core                              | Strong typed models and validation                            | Model-centric and heavy, with version compatibility and API coupling risk                                                        |
| cattrs or dataclasses-focused tooling as core | Good attrs-based mapping; the core uses no dataclasses        | It requires structured models and has little use for ad-hoc objects and exceptions                                               |
| msgspec, orjson, ujson or rapidjson as core   | High-performance JSON encoding                                | Still needs default encoders for custom types, depends on C-extension wheels and is not cycle-safe by default                    |
| jsonpickle as core                            | Serializes arbitrary object graphs with minimal configuration | It includes type metadata and carries security concerns and non-deterministic output, so it is unsuitable for logs and telemetry |

The record names no other alternative. The candidate libraries keep one note each: marshmallow suits
explicit API contracts; Pydantic gives strong typing at a higher dependency weight; cattrs converts
attrs classes and still needs structured models; msgspec is best as an optional fast path; orjson is
fast and still needs custom defaults for complex objects; ujson and rapidjson vary in behavior by
version; jsonpickle carries type metadata and is not log-safe.

The record also keeps a qualitative evaluation matrix. Its ratings are relative and coarse, and a
version support claim is to be checked against the CI matrix before adoption. "Best-effort safety"
means avoiding exceptions in log and telemetry paths.

| Library          | Schema | Best-effort safety | Determinism | Perf | Dependency weight | Cycle safety  | Fit                     |
| ---------------- | ------ | ------------------ | ----------- | ---- | ----------------- | ------------- | ----------------------- |
| safe_encode      | None   | High               | High        | Med  | Low               | High          | Core                    |
| marshmallow      | High   | Low                | High        | Med  | Med               | Low           | Application             |
| Pydantic         | High   | Low                | High        | Med  | High              | Low           | Application             |
| cattrs           | Med    | Med                | Med         | Med  | Low               | Low or varies | Optional or application |
| msgspec          | High   | Low                | High        | High | Med               | Low or varies | Optional                |
| orjson           | None   | Low                | Med         | High | Med               | Low           | Optional                |
| ujson, rapidjson | None   | Low                | Med         | High | Med               | Low           | Optional                |
| jsonpickle       | None   | Med                | Low         | Low  | Med               | Med or varies | Not for core            |

## Consequences and Boundary

The decision has three advantages:

- A stable, dependency-robust core that is safe for logs and diagnostics.
- A clear separation between best-effort encoding and schema validation.
- Optional adapters that add flexibility without core bloat.

It carries two risks:

| Risk                           | Impact                  | Level  | Mitigation                               |
| ------------------------------ | ----------------------- | ------ | ---------------------------------------- |
| Users expect schema validation | Misuse of `safe_encode` | Medium | Documentation and the selection guidance |
| Optional adapters drift        | Inconsistent behavior   | Low    | Keep adapters thin and outside the core  |

One path and two rules complete the boundary:

- The path is the standard-library `json` module with `safe_encode`, and it is the only one.
- Another serializer is a choice of application code, outside the core.
- Such a choice honors the project Python support policy, and the core takes no dependency on a
  library that drops the supported interpreters.

## Evidence and Revisit

The kept owners of these facts are:

- The encoder: `safe_encode` and `SafeJSONEncoder` in
  [`serde/core.py`](../../packages/di-effect-core/src/di_effect_core/serde/core.py).
- The exception encoding: `serialize_exception` in
  [`serde/exceptions.py`](../../packages/di-effect-core/src/di_effect_core/serde/exceptions.py).
- The tests: [`test_serde.py`](../../tests/unit/di_effect_core/test_serde.py).

Checked on 2026-11-15, the code stands against the decision as follows:

- `safe_encode` dispatches on the type through `functools.singledispatch`. It encodes primitives,
  collections, temporal values, enumerations, UUIDs and decimals, detects cycles and caps the
  collection size and the recursion depth. A probe encoded one value of each kind and got JSON-safe
  output.
- A cycle in a list returns a `CycleDetected` marker. A list of 10,000 items returns 101 entries,
  the last of which is a truncation marker. A 200-level nesting returns a `MaxDepthExceeded` marker.
- Read on 2026-12-01: `safe_encode` falls back to `_fallback` for any `Exception` that an encoder
  raises, and `_fallback` never fails: an object that keeps the default representation encodes to
  its qualified class name, any other to its own representation without the memory address of
  CPython's built-in forms, and one whose representation raises to an `Unrepresentable` marker with
  its class name. `SafeJSONEncoder.default` routes an unknown object through `safe_encode`.
- `safe_encode` is named by ten modules under `packages/*/src`: three in the core,
  [`serde/core.py`](../../packages/di-effect-core/src/di_effect_core/serde/core.py),
  [`serde/exceptions.py`](../../packages/di-effect-core/src/di_effect_core/serde/exceptions.py)
  and `result/logging.py`; three in `di_effect_stdlib`, under `logging/core.py`,
  `logging/formatting.py` and `logging/runtime/processors.py`; two in `di_effect_observability`,
  `plugins/logging.py` and `runtime/formatters.py`; one in `di_effect_data`, `ir/storage/canonical.py`;
  and one in `di_effect_cli`, [`report.py`](../../packages/di-effect-cli/src/di_effect_cli/report.py).
  The core does not call it on the hook event path itself
  ([DR-0011](dr-0011-observability-strategy.md)).
- No package manifest declares an orjson, msgpack or msgspec extra, and `DependencyGraph` dumps
  JSON with `json`.

The original record carried a usage example and an optional orjson adapter; the example left with
the appendix, and the adapter with the encode hook.

Related records: [DR-0011](dr-0011-observability-strategy.md) for the observability strategy,
[DR-0023](dr-0023-result-type-definition.md) for the Result type that uses the safe encoder contract,
[DR-0025](dr-0025-optional-dependencies.md) for the optional dependencies and
[DR-0027](dr-0027-hook-contracts.md) for the hook contracts.

Revisit if the safe encoder raises or loses deterministic payload behavior, or if a required
serializer cannot stay outside the core.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P2. The record
changed as follows:

| Version | Date       | Class     | Change                                                                                    |
| ------- | ---------- | --------- | ----------------------------------------------------------------------------------------- |
| 1.7     | 2026-12-01 | Amended   | `json` only; the encode hook, the fast and binary paths and the appendix leave            |
| 1.6     | 2026-10-14 | Amended   | Align the safe encoder contract with `serde/core.py` and keep the trade-offs as rationale |
| 1.5     | 2026-02-19 | Amended   | Shorten the Mermaid labels to meet the lint limits                                        |
| 1.4     | 2026-02-18 | Clarified | Align the hook and optional import paths with the core layout                             |
| 1.3     | 2026-01-29 | Clarified | Align the availability check with `optional_available()`                                  |
| 1.2     | 2026-01-26 | Amended   | Centralize the ADR budget targets in BENCHMARK_SPEC                                       |
| 1.0     | 2026-01-24 | Accepted  | Initial draft and library evaluation                                                      |
