---
subject: di-effect:decision:dr-0027
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/hooks/core.py
    - ../../packages/di-effect-core/src/di_effect_core/events/payloads.py
decision_id: DR-0027
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-10-14
record_reviewed: 2026-11-15
---

# DR-0027: Hook Contracts and Event Taxonomy

## Context

Hooks are the primary extensibility mechanism for observability, optional dependency telemetry and
enterprise integrations. Without a formal contract, hook names and payload fields drift across
modules, and plugins become fragile and hard to evolve.

Enterprise deployments need stable, versioned hook interfaces with strict safety guarantees. A
single event taxonomy reduces ambiguity and gives a predictable integration surface.

The question is how the framework defines a stable hook taxonomy and payload schema that preserves
safety, minimizes overhead and supports long-term extensibility. Two invariants shape the answer:

- Semantic invariant: hook names and payload schemas are stable and versioned.
- Behavioral invariant: hook emission must not raise, and a plugin failure cannot affect core
  execution.

The record also requires six properties:

- Canonical event names for DI resolution, computation execution, scope lifecycle and optional
  dependencies.
- Hook interfaces (`on_event` and `encode`) and the envelope schema the core uses.
- Required payload fields and permitted optional fields for each event.
- Small, JSON-safe and deterministic payloads.
- Safe extension through optional fields without breaking existing plugins.
- Data-only core hooks, with any sink, exporter or retry left to extensions.

It rests on two assumptions:

- Hooks are implemented through pluggy in
  [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py).
- Hooks are no-ops when no plugin is registered.

The record sets these constraints:

- Use pluggy, which is a core dependency, for the hook contracts.
- Curated dependencies are allowed; zero dependency is not a goal.
- Payloads must be safe-encodable ([DR-0026](dr-0026-serialization-strategy.md)).
- Hook errors are swallowed ([DR-0028](dr-0028-error-channel-policy.md)).

Other owners set the remaining constraints, and this record refers to them without restating them:

- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. The
  [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)), and a typing backport may return only after a new
  ruling on Python portability ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never
  dataclasses. [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- The package manifests own the dependency ranges.

The boundary of the record:

- It defines the hook interfaces, the event names, the envelope schema and the error-handling rules
  for core events.
- It does not define sink implementations or plugin configuration.
- Its scope is the hooks of [di-effect-core](../../packages/di-effect-core/README.md).
- Plugin discovery, sink-specific formatting and cross-process aggregation are not part of it.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

## Decision

The framework defines a small hook interface, `on_event` and `encode`. It emits standard
`EventEnvelope` objects under a canonical event taxonomy, and it enforces a no-raise policy for every
hook emission. The core emits structured events only, and plugins handle sinks and side effects.

The interface has two hooks:

| Hook name  | Required arguments     | Purpose                                                         |
| ---------- | ---------------------- | --------------------------------------------------------------- |
| `on_event` | `event: EventEnvelope` | Handles a core event envelope                                   |
| `encode`   | `obj`, `obj_type`      | Custom encoder used by `serde/hooks.py::safe_encode_with_hooks` |

The taxonomy has eight events in this table, each with its required and its optional payload fields.
The code also emits three plan events outside it, `di.plan.compile`, `di.plan.run` and
`di.plan.prune`, which Evidence and Revisit records as a difference.

| Event name             | Required payload fields                                         | Optional payload fields             | Purpose                        |
| ---------------------- | --------------------------------------------------------------- | ----------------------------------- | ------------------------------ |
| `di.resolve.start`     | `dependency`, `scope`, `path`, `backend`                        | None                                | Start DI resolution            |
| `di.resolve.end`       | `dependency`, `scope`, `path`, `backend`, `duration_ms`         | None                                | End DI resolution              |
| `di.resolve.error`     | `dependency`, `scope`, `path`, `backend`, `error`, `error_type` | `error_code`                        | DI resolution failure          |
| `di.computation.start` | `computation`                                                   | None                                | Start computation execution    |
| `di.computation.end`   | `computation`, `duration_ms`                                    | None                                | End computation execution      |
| `di.scope.enter`       | `scope`, `bindings`                                             | None                                | Scope enter                    |
| `di.scope.exit`        | `scope`, `stats`                                                | None                                | Scope exit                     |
| `di.optional.resolve`  | `package`, `spec`, `status`, `version`                          | `error`, `error_type`, `error_code` | Optional dependency resolution |

Every emission carries these envelope fields: `name` as a string, `timestamp` as epoch seconds,
`schema_version` as an integer, `severity` as one of info, warning or error, `payload` as a
JSON-safe mapping, `context` as a mapping, and `tags` as a tuple of strings.

The context mapping carries these keys when they apply: `registry_version`, `graph_version`, `path`
for resolution events, `scope_name` and `backend.map`. It may carry `correlation_id`, `run_id`,
`scope_id`, `trace_id` and `span_id`. Any further optional key is namespaced; the original names a
span identifier with the OpenTelemetry prefix `otel.` as the example.

Three rules follow:

- A payload is JSON-safe or safe-encodable ([DR-0026](dr-0026-serialization-strategy.md)).
- Event payload fields and the envelope schema are additive only. Removing a field is a breaking
  change.
- The context stays a mapping, so emission stays cheap. Hot paths allocate no large object.

Use hooks for observability and optional dependency telemetry only. Keep payloads small and
deterministic, and avoid high-cardinality values. Use the context for optional fields instead of
widening a core signature. Keep the application-layer minimization patterns intact, and add no
implicit runtime wiring through a hook. Use `optional_with_hooks` from
[`optional/hooks.py`](../../packages/di-effect-core/src/di_effect_core/optional/hooks.py) where
optional resolution events are needed.

Each invariant leads to one part of the design:

- Stable contracts: one hook list and one schema, whose current owner is `hooks/core.py`.
- Safety: the emission wrapper suppresses exceptions.

The selected form gives stable, reviewable contracts and safe plugin interoperability. It costs
discipline: hook additions stay additive only.

## Alternatives Rejected

The record weighed three other forms and adopted none.

| Option                       | In its favor                           | Why it was rejected                                           |
| ---------------------------- | -------------------------------------- | ------------------------------------------------------------- |
| Free-form event dictionaries | Flexible and straightforward to extend | It gives no stability guarantee and carries a high drift risk |
| Hard-coded logging in core   | The record states nothing in its favor | It violates output neutrality and testability                 |
| Ad-hoc hook names per module | The record states nothing in its favor | High drift risk                                               |

## Consequences and Boundary

The decision has three advantages:

- Stability: one versioned hook contract.
- Safety: a plugin failure does not affect the runtime.
- Extensibility: new hooks arrive without breaking existing plugins.

It carries two risks:

| Risk                       | Impact                  | Level  | Mitigation                                         |
| -------------------------- | ----------------------- | ------ | -------------------------------------------------- |
| Overloaded payloads        | Performance regressions | Medium | Keep payloads small and use the context            |
| Drift across docs and code | Plugin breakage         | Medium | The current hook owner is the authority; review it |

The record sets three acceptance conditions:

1. `HookSpecs` in `hooks/core.py` exposes `on_event` and `encode`, and the event taxonomy matches
   this record.
2. Hook emission is wrapped and never raises for the six exception types in
   `_HOOK_HANDLER_EXCEPTIONS`; anything else leaves `emit_event` and is recorded as a difference in
   Evidence and Revisit.
3. Unit tests cover the payload schemas.

The [appendix](dr-0027-hook-contracts/appendix.md) holds the decision tree, the boundary diagram and
the two sketches of this record.

## Evidence and Revisit

The kept owners of these facts are:

- The interfaces: `HookSpecs`, `hookspec`, `hookimpl` and `HookManager` in
  [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py).
- The envelope: `EventEnvelope` and `build_event` in
  [`events/envelope.py`](../../packages/di-effect-core/src/di_effect_core/events/envelope.py), with
  `EVENT_SCHEMA_VERSION` in `events/constants.py`.
- The payload builders: `dependency_event`, `computation_event`, `plan_event`, `plan_cache_event`,
  `scope_event` and `optional_event` in
  [`events/payloads.py`](../../packages/di-effect-core/src/di_effect_core/events/payloads.py).
- The context keys: `build_hook_context` in `hooks/core.py` and `current_event_context` in
  `events/context.py`.
- The tests: [`test_event_payloads.py`](../../tests/unit/di_effect_core/test_event_payloads.py) and
  [`test_hooks.py`](../../tests/unit/di_effect_core/test_hooks.py).

Checked on 2026-11-15, the code stands against the decision as follows:

- `HookSpecs` declares exactly `on_event(self, event: EventEnvelope)` and
  `encode(self, obj, obj_type)`. Both are placeholders, which satisfies the data-only rule.
- `EventEnvelope` holds `name`, `timestamp`, `schema_version`, `severity`, `payload`, `context` and
  `tags`, with `EVENT_SCHEMA_VERSION` at 1 and the three severities info, warning and error. A probe
  read the seven field names from an envelope.
- The code emits three event names beyond the taxonomy: `di.plan.compile` in
  `injector/plan_ops/compile.py`, `di.plan.run` in `injector/plan_ops/execute.py` and
  `di.plan.prune` in `injector/plan_cache/ops.py`. They use `plan_event` and `plan_cache_event`, so
  they follow the envelope but they are not in the eight-event table.
- `dependency_event` puts `dependency`, `scope`, `path` and `backend` in the payload and adds
  `duration_ms`, `error`, `error_type` and `error_code` when they apply. `scope_event` sends the
  binding keys, not the bindings, and `optional_event` matches the table.
- `build_hook_context` sets `registry_version`, `graph_version`, `path`, `scope_name` and
  `backend.map`. `current_event_context` adds `correlation_id`, `run_id`, `scope_id`, `trace_id` and
  `span_id` when they are bound.
- The no-raise policy holds for six exception types. `call_hook` catches `AttributeError`,
  `KeyError`, `LookupError`, `RuntimeError`, `TypeError` and `ValueError`. A probe raised `OSError`
  from a handler and `emit_event` propagated it. The narrower tuple is a stated intent in a comment
  in `hooks/core.py`, which keeps business `OSError` and `ArithmeticError` visible.
- `safe_encode_with_hooks` collects the `encode` handler results and returns the first non-None one,
  so a handler that returns None defers ([DR-0026](dr-0026-serialization-strategy.md)).
- The current owner is the code, not this record: `hooks/core.py` and the payload builders hold the
  taxonomy and the field names, and the record keeps the choice and its consequences.

The original record carried two sketches, the hook specification and an emission wrapper. The hook
specification matches the kept `HookSpecs`. The wrapper catches every exception type, and the kept
code catches six. Both moved to the appendix with the difference stated there.

Related records: [DR-0011](dr-0011-observability-strategy.md) for the observability strategy,
[DR-0015](dr-0015-opentelemetry.md) for the OpenTelemetry integration,
[DR-0025](dr-0025-optional-dependencies.md) for the optional dependencies and
[DR-0028](dr-0028-error-channel-policy.md) for the error channel policy. The library is
[pluggy](https://pypi.org/project/pluggy/).

Revisit if a new event cannot use the stable `EventEnvelope` taxonomy, or if emission and encoding
violate the no-raise hook contract.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record
changed as follows:

| Version | Date       | Class     | Change                                                                               |
| ------- | ---------- | --------- | ------------------------------------------------------------------------------------ |
| 1.5     | 2026-10-14 | Amended   | Align the hook event and payload authority with `hooks/core.py`, not this record     |
| 1.4     | 2026-02-18 | Clarified | Align the hook module paths with `hooks.core` and the optional hooks adapter         |
| 1.3     | 2026-02-10 | Amended   | Add `schema_version`, the context identifiers and `error_code` to the event payloads |
| 1.2     | 2026-01-31 | Amended   | Switch to the event envelope (`on_event`) and the encoder hook (`encode`)            |
| 1.1     | 2026-01-29 | Amended   | Reinforce the data-only hooks and the dependency policy                              |
| 1.0     | 2026-01-26 | Accepted  | Initial version                                                                      |
