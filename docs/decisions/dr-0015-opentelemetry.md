---
subject: di-effect:decision:dr-0015
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py
decision_id: DR-0015
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-01-26
record_reviewed: 2026-11-15
---

# DR-0015: Optional OpenTelemetry Integration

## Context

Enterprise environments often standardize on OpenTelemetry. Mandatory instrumentation would
increase the footprint and the operational coupling, so the integration must be opt-in.

The question is how the framework can support OpenTelemetry without imposing mandatory usage or
configuration. Two invariants shape the answer:

- Zero mandatory overhead: the core must run without OpenTelemetry configured or enabled.
- Pluggability: observability hooks enable integrations without changes to the core.

The record also requires five properties:

- Optional plugin-based tracing.
- A clear activation mechanism.
- Stable hook contracts.
- Context propagation across async boundaries through the standard-library `contextvars` module.
- Stable span naming and attribute conventions.

It rests on three assumptions:

- Core dependencies: the OpenTelemetry API and SDK are extension dependencies; exporters are
  optional and managed by the application.
- Exporter configuration: the application configures exporters, not the core.
- Contextvars: async context propagation relies on the standard-library `contextvars` module.

The record sets these constraints of its own:

- Dependency policy: the OpenTelemetry API and SDK are extension dependencies, and the core has no
  tracing dependency.
- Exporter boundary: exporters and vendor SDKs are never core dependencies; they live in extensions
  or in application code.
- Dependency reuse: take the API and the SDK through the extras of the observability manifest, and
  write no custom tracing stack.

Other owners set the remaining constraints, and this record refers to them without restating them:

- Observability hooks follow [DR-0011](dr-0011-observability-strategy.md), and hook names and the
  payload schema follow [DR-0027](dr-0027-hook-contracts.md).
- The official extensions are listed in [DR-0020](dr-0020-enterprise-architecture.md).
- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. The
  [package manifest](../../packages/di-effect-observability/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)), and a typing backport may return only after a new
  ruling on Python portability ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never
  dataclasses. [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- The package manifests own the dependency ranges.

## Decision

The framework provides the OpenTelemetry integration as a plugin that is enabled by registration.
The core emits hooks, and OpenTelemetry lives entirely in optional plugins. An application enables
the integration through the plugin, and the core stays a no-op when the plugin is not registered.

Two notes complete the choice:

- The plugin uses the OpenTelemetry API and SDK directly. If tracing is not configured, it behaves
  as a no-op.
- Span naming and attributes are standardized, so dashboards stay comparable across services.

Each invariant leads to one half of the design:

| Invariant               | Design                   |
| ----------------------- | ------------------------ |
| Zero mandatory overhead | The plugin is registered |
| Pluggability            | Hook-based integration   |

Two rules follow:

1. Enable the OpenTelemetry plugin only when tracing is required.
2. Keep the core observability hooks stable and versioned.

The chosen form costs nothing when it is disabled and is compatible with enterprise stacks. It
requires explicit configuration.

## Alternatives Rejected

The record weighed two other forms and adopted neither.

| Option                | In its favor                           | Why it was rejected                                                                                          |
| --------------------- | -------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| Always-on integration | Turnkey tracing and uniform defaults   | Forces configuration decisions into the core, removes the opt-in boundary and increases operational coupling |
| No integration        | The record states nothing in its favor | It blocks enterprise tracing                                                                                 |

## Consequences and Boundary

The decision has two advantages:

- A dependency-robust core: no mandatory OpenTelemetry configuration.
- Enterprise readiness: it works with standard tracing stacks.

It carries one risk:

| Risk                   | Impact         | Level  | Mitigation                       |
| ---------------------- | -------------- | ------ | -------------------------------- |
| Integration complexity | Setup friction | Medium | Provide example plugins and docs |

The record sets two compatibility rules:

- The OpenTelemetry API and SDK are extension dependencies, and exporters and configuration remain
  owned by the application.
- The hook interfaces stay backward compatible.

The boundary of the record:

- Its scope is the observability extensions of
  [di-effect-observability](../../packages/di-effect-observability/README.md).
- No exporter bundles: the core ships no default exporter or collector.
- No user instrumentation: the core instruments only its own DI events, never user code.
- No implicit enablement: tracing is never enabled by default.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

The [appendix](dr-0015-opentelemetry/appendix.md) holds the boundary diagram.

## Evidence and Revisit

The kept owner of these facts is
[`plugins/opentelemetry.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py),
which holds `OpenTelemetryPlugin`. The `otel` extra of the
[observability manifest](../../packages/di-effect-observability/pyproject.toml) declares
`opentelemetry-api` and `opentelemetry-sdk`. `tests/unit/di_effect_observability/test_opentelemetry.py`
exercises the plugin.

Checked on 2026-11-15, the code stands against the decision as follows:

- No file under `packages` names `opentelemetry`, `opentelemetry.sdk` or any other OpenTelemetry
  module in an import statement. The plugin loads them at run time through the optional-dependency
  probe of
  [`optional/core.py`](../../packages/di-effect-core/src/di_effect_core/optional/core.py), whose
  proxy calls `importlib.import_module` on the recorded import path. A probe imported the plugin
  module in an interpreter without OpenTelemetry installed. That probe found the import clean,
  `enabled` false, `tracer` None, and `on_event` returning without an exception for a resolve event
  and a scope event.
- The plugin handles seven events: `di.resolve.start`, `di.resolve.end`, `di.resolve.error`,
  `di.computation.start`, `di.computation.end`, `di.scope.enter` and `di.scope.exit`. Its manifest
  lists the same seven.
- Span names are the resolve prefix with the dependency label, `di.computation`, and the scope
  prefix with the scope name.
  Attributes include `di.scope`, `di.dependency`, `di.duration_ms`, `di.registry_version`,
  `di.graph_version`, `di.map_backend` and `di.event_schema_version`. It sets no span as the current
  span: it calls `start_span` and ends the span on the matching event.
- `OpenTelemetryPlugin` takes its tracer and its meter from the OpenTelemetry API, through
  `trace.get_tracer` and `metrics.get_meter`. It configures no provider and no exporter, so the
  exporter boundary holds where the API keeps a no-op tracer and meter.
- The plugin reads the event context with the `contextvars` module, and the core binds
  `correlation_id`, `run_id`, `scope_id`, `trace_id` and `span_id` in `events/context.py` on the
  same mechanism.
- `OpenTelemetryPlugin` is not registered anywhere. No entry point names it, and no package code
  registers it. The registration is the caller's step, and
  [the quick reference](../guides/reference/quick-reference.md) shows it.
- The original record took the API and the SDK from the root `pyproject.toml`. That manifest names
  no OpenTelemetry package today. The `otel` extra of the observability manifest declares both, and
  this record names that extra as their owner.

The original record carried two sketches: a plugin whose `on_event` took `name` and `payload` and
opened a current span, and a span-naming block. The kept hook takes one `event` argument, and the
plugin calls `start_span`; the sketches were dropped, and their rules are kept in Consequences and
Boundary.

Related records: [DR-0011](dr-0011-observability-strategy.md) for the observability strategy,
[DR-0020](dr-0020-enterprise-architecture.md) for the extension layout and
[DR-0027](dr-0027-hook-contracts.md) for the hook contracts. The project is
[OpenTelemetry](https://opentelemetry.io/).

Revisit if a supported tracing requirement cannot fit optional registration and standardized spans,
or if unconfigured tracing ceases to be a no-op.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P2. The record
changed as follows:

| Version | Date       | Class     | Change                                                   |
| ------- | ---------- | --------- | -------------------------------------------------------- |
| 2.3     | 2026-01-26 | Amended   | Move the API and SDK to extensions; keep core hooks only |
| 2.2     | 2026-01-26 | Clarified | Clarify the exporter boundary                            |
| 1.0     | 2026-01-21 | Amended   | Propose plugin-based integration                         |
