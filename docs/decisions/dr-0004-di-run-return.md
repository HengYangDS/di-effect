---
subject: di-effect:decision:dr-0004
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py
    - ../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py
decision_id: DR-0004
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0004: Injector.run Return Semantics

## Context

Running a computation through the injector can fail in two ways. The framework can fail: a
dependency is missing or a contract is broken. The business operation can fail. A framework fault
should stop the program at once. A business failure should be a value that the caller composes
with other results. A stable return type also avoids nested wrappers and keeps type checking
predictable.

The question is what `Injector.run` returns, and how framework errors are kept apart from business
errors. Two invariants shape the answer:

- Boundary clarity: a framework error never enters the Result channel.
- Composability: a business error stays a value inside a Result.

The record also requires four properties:

- Type safety: the return type is statically checkable.
- Single-layer result: no Result is nested in another Result.
- Operational clarity: framework exceptions are uniform and observable.
- Async parity: `AsyncInjector.run` returns an awaitable Result under the same boundary rules.

It rests on three assumptions:

- `Injector.run` is the synchronous entry point, and `AsyncInjector` serves async workflows.
- Callers can handle framework exceptions and do not need them inside a Result.
- Code represents a business error as a Result failure and does not raise it.

Other owners set the constraints, and this record refers to them without restating them:

- Result semantics follow [DR-0023](dr-0023-result-type-definition.md). The choice of channel for
  each kind of error follows [DR-0028](dr-0028-error-channel-policy.md).
- Framework exceptions follow the hierarchy of [DR-0007](dr-0007-exceptions-implementation.md).
- Type variables follow [DR-0009](dr-0009-type-variable-management.md).
- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. The
  [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)), and a typing backport may return only after a new
  ruling on Python portability ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never
  dataclasses. [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- Exceptions and results must be encoded safely when they are logged
  ([DR-0011](dr-0011-observability-strategy.md), [DR-0023](dr-0023-result-type-definition.md)).
- The package manifest owns the dependency ranges. Prefer the standard library and the
  dependencies that the manifest declares, and write no bespoke wrapper.

## Decision

`Injector.run` returns one `Result[E, T]`. A framework error is raised as an exception and is never
placed in the Result.

Three rules follow for every computation and every caller:

1. Return a business error as a Failure inside the Result.
2. Raise a framework error as a framework exception.
3. Never wrap a Result in another Result.

Each invariant leads to one half of the design:

| Invariant        | Design                                                                            | Reason                               |
| ---------------- | --------------------------------------------------------------------------------- | ------------------------------------ |
| Boundary clarity | Framework errors are exceptions, never Failure values                             | Immediate failure and clear boundary |
| Composability    | Business errors are Failure values, and `Injector.run` returns one `Result[E, T]` | Single-layer return for composition  |

`AsyncInjector.run` returns `Awaitable[Result[E, T]]` under the same rules.

The chosen form gives a clear boundary and a simple type signature. It costs discipline: code must
use the framework exception types consistently.

## Alternatives Rejected

The record weighed two other return forms and adopted neither.

| Option                                                          | In its favor                                             | Why it was rejected                                                    |
| --------------------------------------------------------------- | -------------------------------------------------------- | ---------------------------------------------------------------------- |
| A nested Result, written `Result[FrameworkError, Result[E, T]]` | The type separates framework errors from business errors | Callers must unwrap twice, and the form is too verbose and error-prone |
| `Optional[T]` with exceptions                                   | The record states nothing in its favor                   | It loses the error payload                                             |

In the first row `FrameworkError` stands for the framework error type. No class in the package has
that name.

## Consequences and Boundary

The decision has three advantages:

- Simple API: `run` has a single return type.
- Clear boundary: framework errors fail fast.
- Type clarity: a type checker sees one return type, `Result`.

It carries two risks:

| Risk                 | Impact               | Level  | Mitigation                                                             |
| -------------------- | -------------------- | ------ | ---------------------------------------------------------------------- |
| Boundary confusion   | Mixed error handling | Medium | Documentation and review                                               |
| Misclassified errors | Incorrect channel    | Medium | The base exception hierarchy, and review of the channel a failure uses |

The record sets three acceptance conditions for the implementation:

1. The framework never nests a Result. A Result inside a Result breaks a rule for the authors of
   computations, and no constructor or run checks the payload.
2. Every framework exception inherits from `Error` in
   [`exceptions/base.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/base.py)
   ([DR-0007](dr-0007-exceptions-implementation.md)).
3. `AsyncInjector.run` returns `Awaitable[Result[E, T]]` with no nested Result.

The boundary of the record:

- It defines the return semantics and the error boundary of `Injector.run`, and it applies to
  [di-effect-core](../../packages/di-effect-core/README.md).
- Framework exceptions are not wrapped into a Result.
- There is one return channel: no nested Result and no dual return.
- A caller's argument mistake raises the built-in `TypeError` or `ValueError`, not a framework
  error.
- `Injector.run` does not retry and does not recover from a framework error.
- The record sets no performance budget. The
  [benchmark guide](../guides/perf/benchmarks.md) holds the performance targets.

A framework error leaves the core only as a raised exception, and a business error crosses to the
caller as a Result failure. The
[appendix](dr-0004-di-run-return/appendix.md) holds the boundary diagram and two usage examples.

## Evidence and Revisit

The code owns the signatures: `Injector.run` in
[`injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)
and `AsyncInjector.run` in
[`injector/variants/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py).
The code stands against the decision as follows:

- Both methods declare `[E, T]` and return `Result[E, T]`, so a type checker learns the error type
  and the value type of the computation from `run`.
- `run` adds no wrapper and converts no exception into a Failure. It returns what the effect of
  the computation returned, and an exception raised inside a computation reaches the caller.
- Running a computation that does not return a Result raises `ContractError`. Both paths check
  the value at the run boundary, through `require_result` in `injector/plan_ops/execute.py`,
  including a `Computation` that was built by hand.
- The check, `is_result_instance`, looks only at the outer value. Nothing refuses a Result whose
  payload is another Result, as the first acceptance condition says.
- Every exception class under `di_effect_core/exceptions` derives from `Error`.
- Argument checks on the run path raise built-in exceptions, which are outside that hierarchy.
  `prepare_computation` raises `TypeError` for a computation that is neither a `Computation` nor a
  callable. `normalize_marker_mode` raises `ValueError` for an unknown marker mode.
- No kept check decides which channel a failure uses. CONTRIBUTING.md records that choice as a
  convention.

The original record carried a signature sketch that raised `ConfigError` for a missing computation.
The kept code raises `TypeError` there, so the sketch was dropped.

Tests exercise both entry points:
[`test_di_flow.py`](../../tests/integration/di_effect_core/test_di_flow.py),
[`test_async_flow.py`](../../tests/integration/di_effect_core/test_async_flow.py) and
[`test_asyncio.py`](../../tests/unit/di_effect_core/injector/test_asyncio.py). The last one checks
that a computation without a Result raises `ContractError`.

Related records: [DR-0002](dr-0002-effect-five-layer.md) for the five-layer effect architecture,
[DR-0007](dr-0007-exceptions-implementation.md) for the exception taxonomy,
[DR-0009](dr-0009-type-variable-management.md) for type variables,
[DR-0023](dr-0023-result-type-definition.md) for the Result type and
[DR-0028](dr-0028-error-channel-policy.md) for the error channel policy.

Revisit if a proposed run boundary nests Result, converts a framework failure into a business
failure, or makes the async and synchronous return contracts diverge.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record
changed as follows:

| Version | Date       | Class    | Change                                                        |
| ------- | ---------- | -------- | ------------------------------------------------------------- |
| 2.4     | 2026-12-01 | Amended  | Typed run; one Result check; nested Result a rule for authors |
| 2.3     | 2026-02-28 | Amended  | Doc maintenance: update Result import paths                   |
| 2.2     | 2026-01-26 | Amended  | Centralize ADR budget targets in BENCHMARK_SPEC               |
| 1.0     | 2026-01-21 | Accepted | Initial return strategy                                       |
