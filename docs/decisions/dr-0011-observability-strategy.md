---
subject: di-effect:decision:dr-0011
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/hooks/core.py
decision_id: DR-0011
decision_status: accepted
owner: architecture-committee
date: 2026-01-22
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0011: Observability Strategy

## Context

Printing from the core, or wiring the core to one logging library, makes the core harder to test
and limits its integration with enterprise observability stacks. The core needs a pluggable
mechanism.

The question is how the framework provides structured observability without binding to a specific
logging library. Two invariants shape the answer:

- Output neutrality: the core does not decide log sinks.
- Safety: observability must not raise exceptions in production paths.

The record also requires five properties:

- Structured events for logging, metrics and tracing.
- Optional integration through plugins.
- Minimal overhead when observability is disabled.
- Reuse of pluggy hooks and of existing observability packages when it is enabled.
- A stable core event taxonomy and payload schema.

It rests on three assumptions:

- Optional sinks: users enable and configure the observability sinks (structlog, Prometheus,
  OpenTelemetry) under the relevant scope.
- Hook-driven: pluggy hooks are the primary emission mechanism.
- Safe encoding: payload encoding never raises and is deterministic.

The record sets four constraints of its own:

- No mandatory logging integration: the core must run without enabling any sink.
- Return, do not print: the core returns data objects only.
- Dependency reuse: use pluggy hooks. Sinks reuse structlog, prometheus-client and OpenTelemetry
  in extensions or in caller code, and the core remains sink-agnostic.
- Exporter boundary: SDK configuration and exporters belong to extensions only. The core never
  instantiates a sink.

Other owners set the remaining constraints, and this record refers to them without restating them:

- The safe encoder contract and its adapters belong to
  [DR-0026](dr-0026-serialization-strategy.md).
- Hook names and the payload schema belong to [DR-0027](dr-0027-hook-contracts.md).
- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. The
  [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)), and a typing backport may return only after a new
  ruling on Python portability ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never
  dataclasses. [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- The package manifests own the dependency ranges.

## Decision

The core emits hook events. Optional plugins implement logging and metrics. In short: the core
emits events, and plugins decide output and sinks.

Three notes complete the choice:

- The core does not import a metrics or tracing SDK directly. Plugins own sink integration.
  Structured logging may use structlog helpers, but it stays opt-in at run time.
- The core emits data objects, and a sink encodes them: a plugin that writes a payload uses the
  safe encoder ([DR-0026](dr-0026-serialization-strategy.md)).
- The core logs only a failure that it contains and cannot raise again; it decides no sink.
- Core events include `registry_version`, `graph_version` and the scope name when applicable.

Each component has one mechanism:

| Component               | Mechanism                                                                                                                                         | Rationale                     |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| Event emission          | `HookManager` in [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py)                                                | Decouples the core from sinks |
| Log payload at the sink | `safe_encode` in [`serde/core.py`](../../packages/di-effect-core/src/di_effect_core/serde/core.py) ([DR-0026](dr-0026-serialization-strategy.md)) | Prevents logging failures     |

Each invariant leads to one half of the design:

| Invariant         | Design                          |
| ----------------- | ------------------------------- |
| Output neutrality | Hooks instead of direct logging |
| Safety            | The safe encoder contract       |

Two rules follow for all code:

1. Use core hooks for all observability events.
2. Implement sinks as plugins: logging, metrics and tracing.

The chosen form is pluggable and testable, and it demands no mandatory usage or configuration. It
costs setup: production telemetry requires a plugin.

## Alternatives Rejected

The record weighed three other forms and adopted none.

| Option                      | In its favor                           | Why it was rejected                                        |
| --------------------------- | -------------------------------------- | ---------------------------------------------------------- |
| Direct logging in the core  | Simple for small projects              | Hard to test, and hard to integrate with enterprise stacks |
| Print in the core           | The record states nothing in its favor | Not testable in production                                 |
| A mandatory logging library | The record states nothing in its favor | Heavy dependency                                           |

## Consequences and Boundary

The decision has two advantages:

- Flexibility: users choose their logging and tracing stacks.
- Testability: hooks can be mocked or disabled.

It carries one risk:

| Risk              | Impact                 | Level  | Mitigation                         |
| ----------------- | ---------------------- | ------ | ---------------------------------- |
| No default output | Troubleshooting harder | Medium | Provide example plugins and guides |

The record binds encoders and plugins with three rules:

- Safe encoding must never raise. A failure is converted to a string.
- A plugin must not raise an exception when logging fails.
- A plugin uses structured payloads, which preserve audit and tracing metadata.

The boundary of the record:

- It defines the core observability hooks and the logging boundary, and it applies to
  [di-effect-core](../../packages/di-effect-core/README.md).
- User logging policy is out of scope.
- No full APM stack: the core holds no storage, no dashboards and no vendor-specific pipelines.
- No mandatory logging: the core does not enforce logging configuration or global handlers.
- No PII governance: users or plugins handle redaction policies.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md)
  holds the performance targets.

The core emits hook events only, and plugins own all sink integrations. The
[appendix](dr-0011-observability-strategy/appendix.md) holds the boundary diagram.

## Evidence and Revisit

The kept owners of these facts are:

- Emission: `HookSpecs`, `HookManager` and `build_hook_context` in
  [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py).
- The safe encoder: `safe_encode` in
  [`serde/core.py`](../../packages/di-effect-core/src/di_effect_core/serde/core.py).
- The sinks: `StructuredLoggingPlugin` in
  [`plugins/logging.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/logging.py),
  `MetricsPlugin` in
  [`plugins/metrics.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/metrics.py)
  and `OpenTelemetryPlugin` in
  [`plugins/opentelemetry.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py).
- The sink dependencies: the extras `logging`, `metrics` and `otel` in the
  [observability manifest](../../packages/di-effect-observability/pyproject.toml).

Checked on 2026-11-15, and for the hooks, the logging and the encoding on 2026-12-01, the code
stands against the decision as follows:

- `HookSpecs` declares one hook, `on_event`. `HookManager.emit_event` passes one
  `EventEnvelope` as the `event` argument of `on_event`. A sampler can stop the emission before any
  handler runs, and `call_hook` goes on to the next handler when one fails.
- No file under `packages/di-effect-core` imports structlog, prometheus-client or OpenTelemetry.
  Two files there name these distributions, as entries of the optional-dependency catalog:
  `ids.py` and
  [`packages.py`](../../packages/di-effect-core/src/di_effect_core/optional/_catalog/packages.py)
  under `optional/_catalog`.
- The core manifest declares six runtime dependencies: attrs, packaging, pyrsistent, pluggy,
  lazy-object-proxy and cachetools. None is a logging, metrics or tracing library.
- No file under `packages/di-effect-core/src` calls `print`, and none configures a logging handler
  or level. The core writes a log record only for a failure that it contains and cannot raise
  again: `contained` in `hooks/core.py` logs the exception of a handler, the sampler or a plugin
  lifecycle call once at warning level with its traceback. A scope teardown raises its failures.
- `build_hook_context` puts `registry_version`, `graph_version`, `path`, `scope_name` and
  `backend.map` into the context of an event.
- The injector modules for plans, the plan cache and resolution, the async executor and resolver,
  and `scope_context_base` in
  [`injector/scopes.py`](../../packages/di-effect-core/src/di_effect_core/injector/scopes.py) ask
  `HookManager.has_listeners` and build no event when it returns false.
- Hook emission contains every `Exception` that a handler, the sampler or a plugin's lifecycle
  call raises, logs it once, and goes on; what is a `BaseException` and not an `Exception`, such as
  a cancellation or an interpreter exit, passes.
- `safe_encode` never fails: an encoder that raises any `Exception` falls back to a text of the
  object, and an object whose `__repr__` raises is written as an `Unrepresentable` marker with its
  class name ([`serde/core.py`](../../packages/di-effect-core/src/di_effect_core/serde/core.py)).
- The core does not encode an event before it emits it. No file under `events`, `hooks` or
  `injector` names `safe_encode`. `StructuredLoggingPlugin.on_event` applies `safe_encode` to the
  payload, the context, the tags and the timestamp that it receives.
- `OpenTelemetryPlugin` takes its tracer and its meter from the OpenTelemetry API. It configures no
  provider and no exporter.

The original record carried three sketches: a hook specification, an emit helper and a structlog
plugin. All three gave `on_event` the arguments `name` and `payload`. The kept hook takes one
`event`, and pluggy refuses a plugin with the sketched arguments, so the sketches were dropped.

[`test_hooks.py`](../../tests/unit/di_effect_core/test_hooks.py) checks that a handler which raises
`RuntimeError` does not stop the next handler, and that a sampler controls emission.
[`test_logging.py`](../../tests/unit/di_effect_observability/test_logging.py) exercises the logging
plugin.

Related records: [DR-0015](dr-0015-opentelemetry.md) for the OpenTelemetry integration,
[DR-0026](dr-0026-serialization-strategy.md) for the safe encoding contract and
[DR-0027](dr-0027-hook-contracts.md) for the hook contracts and the event taxonomy. The sink
libraries are [structlog](https://www.structlog.org/en/stable/) and
[prometheus-client](https://pypi.org/project/prometheus-client/).

Revisit if disabled observation changes application behavior, a hook emission raises into a
production path, or a sink requirement would add a mandatory observability SDK to core.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record
changed as follows:

| Version | Date       | Class     | Change                                                                       |
| ------- | ---------- | --------- | ---------------------------------------------------------------------------- |
| 2.3     | 2026-12-01 | Amended   | Hooks contain every Exception; core logs only what it contains; sink encodes |
| 2.2     | 2026-01-26 | Clarified | Clarify sink-agnostic logging boundary                                       |
| 1.0     | 2026-01-22 | Accepted  | Initial hook strategy                                                        |
