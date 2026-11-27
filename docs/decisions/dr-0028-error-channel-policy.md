---
subject: di-effect:decision:dr-0028
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/exceptions/base.py
    - ../../packages/di-effect-core/src/di_effect_core/result/base.py
decision_id: DR-0028
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-10-14
record_reviewed: 2026-11-15
---

# DR-0028: Exception vs Result Error Channel Policy

## Context

di-effect-core uses exceptions and Result side by side. Without one policy, two modules can treat the
same failure differently, which leaves the logs, the tests and the operational dashboards ambiguous.
An enterprise system needs explicit error channels for consistent handling, auditability and
observability, and a central policy keeps the modules from drifting apart.

The question is when the framework raises an exception and when it returns a Result failure.

Two invariants shape the answer:

- Boundary clarity: a framework failure never enters the Result channel.
- Explicit conversion: the capture of an exception is explicit and localized to a boundary API.

The record also requires five properties:

- A classification of framework failures against business failures.
- Defined conversion boundaries: the injector run and the safe Result API.
- Error payloads that stay safe for logging and observability.
- No nested and no dual-channel error return.
- Structured diagnostics for a framework error: a key, a path, suggestions and cycle detail.

It rests on two assumptions: a dependency-injection configuration error, a registry error and an
optional-dependency error are framework failures, and a domain failure is represented in Result as a
value.

It sets two non-goals: no global wrapping of exceptions and no automatic recovery; and no
replacement of a user error model or a domain error taxonomy.

Other owners set the constraints:

- The Result core and its safe API belong to [DR-0023](dr-0023-result-type-definition.md), and the
  framework exception hierarchy belongs to
  [DR-0007](dr-0007-exceptions-implementation.md).
- A structured log uses the safe encoding of [DR-0026](dr-0026-serialization-strategy.md), and a
  hook error is swallowed ([DR-0027](dr-0027-hook-contracts.md)).
- Python 3.12 is the runtime floor, and the code also runs on 3.13 and 3.14. Each package manifest
  declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on
  the three interpreters.
- Typing names come from the standard library, and runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)).
- Value objects are `attrs` classes with `attrs.frozen`, and no package imports `dataclasses`.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds that rule.
- Dependency ranges live in each package manifest and are pinned by `uv.lock`.

The record defines the error channel policy for [di-effect-core](../../packages/di-effect-core/README.md).
The modeling of a domain error and an external exception hierarchy are outside it.

## Decision

The framework raises an exception for a framework failure and returns a Result failure for a
business or domain failure, with an explicit conversion only at a defined boundary.

Each invariant maps to one column of the policy:

| Invariant           | How the policy guarantees it                                                                                         |
| ------------------- | -------------------------------------------------------------------------------------------------------------------- |
| Boundary clarity    | A framework error raises an exception ([DR-0007](dr-0007-exceptions-implementation.md))                              |
| Explicit conversion | The boundary APIs capture an exception, and core composition does not ([DR-0023](dr-0023-result-type-definition.md)) |

Each scenario has one channel:

| Scenario                                | Channel        | Owner                                                                       |
| --------------------------------------- | -------------- | --------------------------------------------------------------------------- |
| DI misconfiguration, a missing binding  | Exception      | `DependencyNotFoundError` ([DR-0007](dr-0007-exceptions-implementation.md)) |
| Scope mismatch or version conflict      | Exception      | `ContractError` ([DR-0007](dr-0007-exceptions-implementation.md))           |
| Optional dependency missing or mismatch | Exception      | `DependencyError` ([DR-0025](dr-0025-optional-dependencies.md))             |
| Config validation failure               | Exception      | `ConfigError` ([DR-0021](dr-0021-config-dsl-syntax-sugar.md))               |
| Domain or business validation failure   | Result Failure | `Result.failure` ([DR-0023](dr-0023-result-type-definition.md))             |
| A user function throws, capture asked   | Result Failure | `attempt` ([DR-0023](dr-0023-result-type-definition.md))                    |
| Hook or plugin failure                  | Swallowed      | Never propagated ([DR-0027](dr-0027-hook-contracts.md))                     |

Four notes fix the details:

- The injector run returns a Result for a business error and raises a framework exception
  ([DR-0004](dr-0004-di-run-return.md)).
- A framework exception inherits from `Error` in `di_effect_core.exceptions`.
- A Result failure is a value. An exception serves as control flow for a framework error.
- A framework error payload carries the key identity and the resolution path when it has them.

The design derives from the invariants in two steps. Boundary clarity makes a framework failure an
exception, and explicit conversion keeps capture at the boundary APIs. The boundary stays visible: a
framework error does not cross into Result, and a business error does not raise by default. The
[appendix](dr-0028-error-channel-policy/appendix.md) holds the selection tree, the boundary diagram
and a usage example.

## Alternatives Rejected

The record weighed three options: two rejected in the table, and the dual channel with an explicit
boundary, which was selected.

| Option                    | Assessment              | Conclusion  |
| ------------------------- | ----------------------- | ----------- |
| Exceptions for everything | Not composable          | Not adopted |
| Result for everything     | Hides framework failure | Not adopted |

The record gives one reason in more detail for each: an exception-only design gives simple control
flow, but it is not composable and observes an expected failure poorly; a Result-only design gives a
uniform return type, but it hides a framework failure and a misconfiguration.

The dual channel with an explicit boundary was selected for its clear separation, its composability
for a business error and its fast failure for a framework problem. Its constraint is a strict
discipline and documentation.

## Consequences and Boundary

The decision has three advantages:

- Consistency: one policy across the modules.
- Observability: an error is classified and safe-encoded the same way everywhere.
- Composability: a business failure stays a value.

It carries two risks:

| Risk              | Impact                   | Level  | Mitigation                                             |
| ----------------- | ------------------------ | ------ | ------------------------------------------------------ |
| Misclassification | Wrong channel usage      | Medium | A review checklist and examples                        |
| Nested Results    | Confusing error handling | Medium | An explicit ban in [DR-0004](dr-0004-di-run-return.md) |

The record sets three acceptance conditions for the implementation:

1. The injector run never returns a nested Result.
2. Every framework exception inherits from `Error`.
3. The safe API is the only boundary that captures an exception.

The boundary of the record: it covers the error boundary of the core. The declared Result and
exception owners define the current behavior, and [DR-0023](dr-0023-result-type-definition.md) and
[DR-0007](dr-0007-exceptions-implementation.md) keep the reasons for those contracts. The record
explains why a framework failure and a business failure stay distinct; the current owner governs the
selection of a channel and the conversion at the boundary.

The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds the
performance targets, and that guide does not name this record.

## Evidence and Revisit

The code owns the channels: the hierarchy is
[`exceptions/base.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/base.py) with its
submodules, and the Result channel is
[`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py) with the safe
boundary in
[`result/safe.py`](../../packages/di-effect-core/src/di_effect_core/result/safe.py).

The code stands against the decision as follows:

- Each exception named in the matrix exists with that name and derives from `Error`:
  `DependencyNotFoundError`, `ContractError`, `DependencyError` and `ConfigError`. `Error` derives
  from `Exception`.
- A probe resolved an unregistered type. It raised `DependencyNotFoundError`, not a Result, and the
  error carried a context with the key, the key type, the path, the registry version, the scope,
  the suggestions and the cycle, plus an error code.
- A business failure is a value, and `attempt` captures the eight built-in types of
  `DEFAULT_SAFE_EXCEPTIONS` as a Failure.
- The safe API is not the only capture site in the core. Checked on 2026-11-15,
  `IO.from_callable` in `computation/io.py` and `BatchExecutor.execute_one` in
  `concurrency/asyncio.py` also capture the default set and return a Failure, and
  `HookEventBus.publish` in `events/bus/hooks.py` captures any `Exception` from the hook manager
  and returns a Failure. A framework `Error` raised by a hook handler therefore reaches the caller
  of that bus as a Result failure, and the matrix row on hooks holds for the hook manager, which
  logs the six built-in types it names and continues, not for this wrapper.
- A raised exception inside a core combinator escapes, which the record of the Result core states
  too; no core path turns a framework failure into a Failure value.

Related records: [DR-0004](dr-0004-di-run-return.md) for the run return semantics,
[DR-0007](dr-0007-exceptions-implementation.md) for the exception hierarchy,
[DR-0021](dr-0021-config-dsl-syntax-sugar.md) for the config adapter,
[DR-0023](dr-0023-result-type-definition.md) for Result,
[DR-0025](dr-0025-optional-dependencies.md) for optional dependencies,
[DR-0026](dr-0026-serialization-strategy.md) for the safe encoder and
[DR-0027](dr-0027-hook-contracts.md) for the hook contracts.

Revisit if a framework failure is represented as a business Result failure, or a required conversion
cannot be expressed at an explicit and documented boundary.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class    | Change                                                                 |
| ------- | ---------- | -------- | ---------------------------------------------------------------------- |
| 1.2     | 2026-10-14 | Amended  | Align the error-channel authority with the Result and exception owners |
| 1.1     | 2026-02-28 | Amended  | Doc maintenance: update Result import paths                            |
| 1.0     | 2026-01-26 | Accepted | Initial version                                                        |
