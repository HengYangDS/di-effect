# Design: Telemetry Acceptances

## Context

The capability is carried by one module, `di_effect_observability.plugins.opentelemetry`, and two
test modules. The plugin reads the global tracer and meter when it is constructed and hands each
span a parent from its own stack of open spans; with none open it takes the application's current
span. The application owns the providers and the exporters.

The unit module builds a tracer and a meter of its own and assigns them to the plugin, so the
plugin's own path to the application's provider is never taken. `tests/services/telemetry/` reaches
a real Collector, but pytest's settings ignore `tests/services`, and the proof runs no session that
re-enables it.

`opentelemetry-exporter-otlp-proto-http` was pinned only in the `services` dependency group, so an
in-process OTLP round trip could not run where the proof runs pytest.

## Goals / Non-Goals

Goals: each scenario names a test that fails when its clause breaks, and the tests run wherever the
proof runs pytest.

Non-goals: changing the plugin, a provider, an exporter or the Collector stack; collecting
`tests/services` in a default run.

## Decisions

### D1 — The SDK scenario runs as the application would

`nested spans with the SDK's own exporter` runs a separate process that builds the plugin before
`opentelemetry.trace` is in `sys.modules`. The process then creates the SDK's provider with an
in-memory exporter and makes it global, then resolves a dependency that needs another one inside a
scope. A separate process is what makes the before-import order observable: `set_tracer_provider`
takes one provider per process, and a test that set it would decide the provider for every other
test in the run.

Measured on the locked 1.46.1: the plugin, built before any OpenTelemetry module is imported,
reports enabled, and its spans reach the exporter the application configures afterwards, because the
API's tracer is a proxy that binds to the provider when one is set. The test asserts that order
(`imported_before is False`) rather than trusting it, checks the two resolution spans are one trace
with the inner under the outer, and checks that every attribute of a bare span (one with no run and
no graph version in its context) has a value. The bare resolution runs with its own plugin instance
and exporter so it does not corrupt the nesting test's span stack, and the check reads
`report["bare_spans"]`: a plugin that emitted `None`-valued attributes and relied on the SDK would
fail it, which is the behaviour `_present` guards.

### D2 — The slow scenario resolves, rather than replaying events

`a slow dependency keeps its event` asks for a threshold below the time a resolution takes. A
dependency whose constructor sleeps 20 ms against the fixture's 5 ms threshold is resolved through
the injector, so the duration the plugin reads is the injector's measurement, not a number the test
invented. After the review, its scenario line names only this test; the two tests that carry the
requirement's other clauses — `di.run_id` on a span, and attributes without a value left out —
belong to the two scenarios that now state those clauses in their own WHEN/THEN.

### D3 — The Collector scenario names two tests, and says which run where

`telemetry reaches an OTLP receiver over HTTP` and `telemetry reaches a Collector` are two separate
scenarios after the review. The first names the in-process OTLP test, which the proof runs. The
second names the Collector service test, which runs only under `nox -s services` because
`.config/checks/pytest/pytest.toml` ignores `tests/services`; the proof thus falsifies the export
path in process and against a real Collector only under `nox -s services`. Each scenario names
exactly one test, so no proof-borne test is hidden alongside a services-only test. This Change
records the split here rather than softening either scenario's words.

### D4 — The OTLP exporter joins the group where pytest runs

`opentelemetry-exporter-otlp-proto-http` is pinned `>=1.45.2` in `services` and resolves to 1.46.1
in the lock. The `test` group takes the same pin. The lock gains two lines under the `test` group
membership entry. The transitive closure of the exporter adds four packages beyond what the `test`
group previously resolved: `opentelemetry-exporter-otlp-proto-http`, `opentelemetry-exporter-otlp-
proto-common`, `opentelemetry-exporter-otlp-common` (both common packages versioned `0.67b1`, beta
releases that come with the stable exporter at 1.46.1) and `googleapis-common-protos`, in addition
to `opentelemetry-proto` (already noted) and `opentelemetry-exporter-http-transport` (also beta).
The beta versions are transitive pins; this Change cannot choose different ones. The `services`
group pin stays in place because `nox -s services` syncs both groups and would otherwise pick up the
`test` pin; either could be dropped once the other covers it, but this Change makes no such edit.

### D5 — Where the new tests live

The two process-level tests sit in `tests/integration/di_effect_observability/`, beside the package
they exercise: each starts a process, and one starts a listener. The slow-resolution test joins the
unit module, because it reuses that module's fixture and measures one event.

## Risks / Trade-offs

- The separate-process tests depend on the locked OpenTelemetry version's proxy behaviour: a future
  version that binds the tracer eagerly would fail D1's test, which is the point. The version is
  pinned through `di-effect-observability[otel]` in the same group.
- The Collector service test still does not run in the proof. Nothing here changes that; the design
  records it so the binding is not read as more than it is.
- The `test` group grows by the exporter's transitive packages, two of them beta-versioned (D4). The
  proof's behaviour gate syncs that group.

## Review

Filled in after the independent review, under `## 4. The review's findings` in `tasks.md`.
