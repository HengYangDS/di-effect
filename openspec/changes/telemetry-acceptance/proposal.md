# Proposal: Bind Telemetry To The Receivers That Observe It

## Why

`telemetry` states three requirements and three scenarios, and no scenario named a test. The
behaviour lives in `di-effect-observability`'s OpenTelemetry plugin and in two test modules that
nothing connected to the words: `tests/unit/di_effect_observability/test_opentelemetry.py`, which
hands the plugin a tracer of its own, and `tests/services/telemetry/test_collector.py`, which the
default run excludes because it starts a Compose stack.

Two of the requirement's clauses had no test at all. A plugin built before the application
configured the SDK's provider was never exercised — every unit test replaced the plugin's tracer —
so nothing noticed if the plugin's spans stopped reaching an application's exporter. And a
resolution that is actually slow was never resolved: the slow-dependency test emitted the events by
hand. The third scenario names a Collector, and the one test that reaches a real Collector runs only
under `nox -s services`, so the proof could not falsify it either.

## What Changes

- Three tests are added, one per clause the capability could not falsify:
  `test_application_configured_sdk.py` runs an application that builds the plugin before
  `opentelemetry.trace` is in `sys.modules`, then configures an in-memory exporter and resolves a
  nested dependency; it checks the two nested spans, one trace, and that a bare resolution (no run,
  no graph version in context) produces no span with an empty attribute; `test_otlp_export.py`
  starts an OTLP receiver over HTTP, exports a run to it, and decodes what arrives; the unit module
  gains a resolution of a dependency that takes longer than the slow-dependency threshold.
- The requirement's three clauses now have three scenarios, each naming its own test. The slow
  scenario names the new injector-level test only; the omission and run-id clauses get their own
  scenarios bound to the existing unit tests.
- The Collector scenario and the OTLP-receiver scenario are now two separate scenarios: the first
  names the in-process OTLP test (proof-borne), the second names the Collector service test
  (`nox -s services` only). No proof-borne test is hidden alongside a services-only test.
- `opentelemetry-exporter-otlp-proto-http` joins the `test` dependency group at the version the
  `services` group already pins, so the proof can run the OTLP round trip in process.
- `tests/unit/repository/test_spec_acceptance.py` adds `telemetry` to `BOUND`.

Out of scope: changing the plugin, a provider the application configures, an exporter, or the
Collector stack; moving the service test into the default run.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telemetry`: the three scenarios gain acceptance lines; their text does not change.

## Impact

- Dependencies: one package the `services` group already pins joins the `test` group; `uv.lock` gains
  two lines and resolves no new version.
- Tests: two new modules under `tests/integration/di_effect_observability/`, one test added to the
  unit module, and one line in `test_spec_acceptance.py`.
- No product code changes and no behaviour changes.
