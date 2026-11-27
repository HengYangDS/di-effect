---
subject: di-effect:decision:dr-0007
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/exceptions/base.py
    - ../../packages/di-effect-core/src/di_effect_core/exceptions/context.py
decision_id: DR-0007
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-01-26
record_reviewed: 2026-11-15
---

# DR-0007: Framework Exceptions Taxonomy

## Context

A coherent exception taxonomy drives consistent error codes, logging and observability.
di-effect-core must own this behavior, to avoid coupling to prior packages and to preserve
independent evolution across the core modules. A dedicated exception base inside di-effect-core
ensures stable semantics for the injector, backends, serde and optional modules without relying on
an external implementation.

The question is whether di-effect-core implements its own exception hierarchy or depends on an
external implementation. Three invariants shape the answer:

- Consistency: framework errors share a common base and metadata shape.
- Separation: framework errors are distinct from business errors.
- Ownership: di-effect-core controls exception semantics.

The record sets eight functional requirements:

- Structured logging: exceptions must be safely serializable for logs.
- Immutable context: error context is persistent and safe to merge.
- Stable fingerprint: deduplication and metrics need a stable identifier.
- Flat taxonomy: subclasses remain shallow and predictable.
- Observability hooks: error lifecycle events are emitted through hooks.
- Error codes: framework errors carry stable, searchable error codes.
- Context limits: context size is bounded, to avoid unbounded growth.
- DI diagnostics: error payloads include the key, the path, the suggestions and the cycle detail
  when available.

It rests on three assumptions:

- Immutable context: error context uses pyrsistent structures for safe merging.
- Structured logs: the observability pipeline reads the structured fields code, context and
  message.
- Core ownership: framework errors live in `di_effect_core.exceptions`.

Other owners set the constraints, and this record refers to them without restating them:

- Result boundary: the error channel policy follows
  [DR-0028](dr-0028-error-channel-policy.md), and Result semantics follow
  [DR-0023](dr-0023-result-type-definition.md).
- Observability: exceptions support structured output and hooks
  ([DR-0011](dr-0011-observability-strategy.md)).
- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Typing portability: typing names come from the standard library. Runtime backport wrappers are
  retired ([DR-0008](dr-0008-backports-integration.md)), and a typing backport may return only after
  a new ruling on Python portability ([DR-0032](dr-0032-python-portability-boundary.md)).
- Project standard: simple value objects use
  [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- Implementation locality: exceptions are implemented in `di_effect_core.exceptions` and are not
  reused from other packages.
- Dependency policy: use attrs and pyrsistent for immutable context, and avoid unnecessary heavy
  dependencies in the error path.
- Dependency reuse: prefer mature packages that the package manifest declares, and avoid bespoke
  frameworks.
- Dependency versions: the package manifest owns the version ranges.

## Decision

di-effect-core implements `di_effect_core.exceptions` with a core `Error` base class and a flat
hierarchy of framework-specific error subclasses.

Each invariant has its guarantee in the design:

| Invariant   | How the design guarantees it                           |
| ----------- | ------------------------------------------------------ |
| Consistency | Single base exception contract                         |
| Separation  | Result errors and framework exceptions remain distinct |
| Ownership   | Core controls exception semantics and evolution        |

Three objects carry the design:

| Component        | Data structure                                                                                         | Rationale                                     |
| ---------------- | ------------------------------------------------------------------------------------------------------ | --------------------------------------------- |
| Base error       | `Error` in [`exceptions/base.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/base.py) | Immutable context and structured logging      |
| Framework errors | Flat subclasses                                                                                        | Predictable taxonomy without deep inheritance |
| Hook emission    | `HookManager` in [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py)     | Pluggable observability events                |

Four rules complete the decision:

- Error codes follow a stable prefix scheme, for example `DI-REG-001`, and remain immutable once
  published.
- Context merge is shallow, right-biased and bounded by a maximum key count, to keep logs
  predictable.
- Subclass depth is limited to two, from `Error` to a category and from the category to a specific
  error, to keep taxonomies flat.
- DI errors include the structured fields `key`, `key_type`, `path`, `registry_version`, `scope`,
  `cycle` and `suggestions` when applicable.

Three rules guide the choice of channel:

- Use `Error` subclasses for framework and infrastructure failures.
- Use [Result](dr-0023-result-type-definition.md) for business-domain errors and expected control
  flow.
- Keep error codes stable and context shallow for log-safe diagnostics.

In short, framework failures are exceptions, and business failures use Result as
[DR-0028](dr-0028-error-channel-policy.md) rules.

The design follows from the invariants in three steps:

1. The separation invariant keeps business failures in Result and makes framework failures
   exceptions.
2. Ownership and consistency define a core `Error` base in `di_effect_core.exceptions`.
3. The observability requirements add stable error codes, immutable context and hook emission.

The selected implementation is self-contained, with a stable contract and clear ownership. It
requires ongoing maintenance and tests.

The record's examples carry two more notes. Context is persistent and shallow, and small, stable
keys are preferred. Error codes are stable identifiers for metrics and support playbooks. The
[appendix](dr-0007-exceptions-implementation/appendix.md) holds the decision tree, the boundary
diagram and the base error example.

## Alternatives Rejected

The record weighed two other forms and adopted neither.

| Option                           | In its favor                           | Why it was rejected                                                     |
| -------------------------------- | -------------------------------------- | ----------------------------------------------------------------------- |
| Reuse an external exception base | Lower initial implementation effort    | Coupling to prior packages, constrained evolution and the risk of drift |
| Minimal exceptions, strings only | The record states nothing in its favor | Poor observability and auditability                                     |

## Consequences and Boundary

The decision has two advantages:

- Unified semantics: consistent error payloads and logging.
- Core ownership: di-effect-core controls error behavior and evolution.

It carries two risks:

| Risk                | Impact                     | Level  | Mitigation                        |
| ------------------- | -------------------------- | ------ | --------------------------------- |
| Maintenance burden  | More core code to support  | Medium | Contract tests and record updates |
| Behavior divergence | Cross-module inconsistency | Low    | Shared base class and guidelines  |

The boundary of the record:

- It defines the framework exception base class and the implementation policy, and it applies to
  [di-effect-core](../../packages/di-effect-core/README.md).
- Domain errors are out of scope: the record does not standardize business or domain exceptions.
- Deep hierarchies are not a goal: no deep inheritance trees and no mixin-heavy errors.
- Localization is out of scope: the record covers neither error translation nor
  internationalization.
- Framework exceptions remain inside the core, and domain errors flow through Result.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

## Evidence and Revisit

The code owns the types: `Error` in
[`exceptions/base.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/base.py),
`build_error_context` in
[`exceptions/context.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/context.py)
and twelve concrete errors in the modules under `di_effect_core/exceptions`. Checked on 2026-11-15
with Python 3.12, the code stands against the decision as follows:

- Every exception class under `di_effect_core/exceptions` derives from `Error`. The package file
  `exceptions/__init__.py` is empty, so `Error` is imported from `exceptions/base.py`.
- `Error` takes a message, an optional code and keyword context. `with_context` returns a new error
  with the new keys merged over the old ones. The base keeps at most eight keys, the last eight.
- Merging fails on seven of the twelve concrete errors. `with_context` and `with_code` rebuild the
  error through the constructor of its own class. `DependencyNotFoundError`,
  `DependencyCycleError` and the five errors under `exceptions/runtime/` define other
  constructors, so both methods raise `TypeError` on them. The requirement that context is safe to
  merge holds for `ConfigError`, `ContractError`, `InjectionError`, `DependencyError` and
  `InvalidScopeError`.
- The key bound does not reach the runtime errors. `_ResourceLimitError` stores the context it is
  given without the limit.
- The context is built by `map_backend`, which selects `immutables` when that package is installed
  and `pyrsistent` otherwise. The record's assumption and its dependency policy name pyrsistent
  alone. The core manifest declares `pyrsistent` as a dependency and `immutables` as an extra, and
  [DR-0029](dr-0029-mapbackend-strategy.md) holds the ruling on the map backend.
- No module under `di_effect_core/exceptions` imports attrs. `Error` is a plain exception class
  with slots.
- `to_log_dict` returns the type, the message, the code and the context, and its result serializes
  to JSON for each of the twelve errors. `fingerprint` returns the class name, joined with the code
  when one is set.
- Six concrete errors declare a default code of their own: `ContractError`,
  `DependencyCycleError`, `DependencyError`, `DependencyNotFoundError`, `InjectionError` and
  `InvalidScopeError`. The five errors under `exceptions/runtime/` declare none and inherit
  `DI-CONTRACT-001` from `ContractError`, so the code does not tell them apart. `ConfigError`
  declares none and inherits none: its code is empty unless the caller passes one. The requirement
  that framework errors carry stable, searchable codes is not met for `ConfigError`.
- `build_error_context` builds the seven fields the decision names, and it adds `lazy` when the
  caller passes it. `DependencyNotFoundError` and `DependencyCycleError` use it.
- The depth limit is exceeded. `CacheSizeExceededError`, `GraphSizeExceededError`,
  `ResolutionDepthExceededError`, `ResolutionTimeoutError` and `FactoryTimeoutError` sit three
  levels below `Error`, through `ContractError` and `_ResourceLimitError`. That layer entered the
  code on 2026-05-10. The other seven concrete errors sit one level below `Error`.
- No class under `di_effect_core/exceptions` emits a hook event. The synchronous and the async
  resolver emit `di.resolve.error` through `HookManager` when a resolution fails with one of the
  exception types that each resolver lists, and the core names no other error event.

The original record carried a sketch of the error base whose constructor took the context as one
mapping. The kept constructor takes keyword context, and the kept class also has `with_code`,
`fingerprint` and `to_log_dict`, so the sketch was dropped. The base error example in the appendix
still runs.

Tests exercise the hierarchy:
[`test_exceptions.py`](../../tests/unit/di_effect_core/test_exceptions.py).

Related records: [DR-0004](dr-0004-di-run-return.md) for the return semantics of `Injector.run`,
[DR-0011](dr-0011-observability-strategy.md) for the observability strategy,
[DR-0027](dr-0027-hook-contracts.md) for hook contracts and the event taxonomy,
[DR-0023](dr-0023-result-type-definition.md) for the Result type and
[DR-0028](dr-0028-error-channel-policy.md) for the error channel policy.

Revisit if an error loses its published code or required resolution context, or a new taxonomy
needs inheritance deeper than the declared flat hierarchy.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record
changed as follows:

| Version | Date       | Class    | Change                                          |
| ------- | ---------- | -------- | ----------------------------------------------- |
| 3.1     | 2026-01-26 | Amended  | Centralize ADR budget targets in BENCHMARK_SPEC |
| 1.0     | 2026-01-21 | Accepted | Initial reuse decision                          |
