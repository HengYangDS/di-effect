# telemetry Specification

## Purpose

Telemetry of the `di-effect-observability` hook plugins: the OpenTelemetry spans and metrics of
resolutions, computations and scopes, how they nest, and their export over OTLP to a receiver.
Exporters and providers stay the application's to configure.

## Requirements

### Requirement: The OpenTelemetry Plugin Emits Nested Spans Once The SDK Is Installed

The OpenTelemetry plugin of `di-effect-observability` MUST be active whenever the OpenTelemetry API
and SDK are installed, whether or not the application imported their modules first, and a dependency
resolved inside another's resolution or inside a scope MUST be a child of that span. Exporters stay
the application's to configure.

#### Scenario: nested spans with the SDK's own exporter

- GIVEN the OpenTelemetry SDK with an in-memory span exporter configured by the application
- WHEN a dependency that needs another dependency is resolved with the plugin registered
- THEN the exporter MUST hold two spans, the inner one a child of the outer one in the same trace
- AND no span MUST hold an attribute whose value is empty
- Acceptance:
  tests/integration/di_effect_observability/test_application_configured_sdk.py::test_an_application_configured_exporter_receives_nested_resolution_spans,
  tests/unit/di_effect_observability/test_opentelemetry.py::test_a_span_carries_only_attributes_with_values

### Requirement: Spans Keep Their Events And Carry Only Values

The plugin MUST record the slow-dependency event before the span ends, MUST omit an attribute that
has no value, and MUST put `di.run_id` on a span whose run has one.

#### Scenario: a slow dependency keeps its event

- GIVEN a slow-dependency threshold below the time that a resolution takes
- WHEN the dependency is resolved
- THEN its span MUST hold the `slow_dependency` event
- Acceptance:
  tests/unit/di_effect_observability/test_opentelemetry.py::test_a_slow_resolution_through_the_injector_keeps_its_event

#### Scenario: an attribute without a value is left out

- GIVEN a span whose context carries no value for one attribute the plugin would record
- WHEN the span ends
- THEN the span MUST NOT hold that attribute, with no value and with no empty value
- Acceptance:
  tests/unit/di_effect_observability/test_opentelemetry.py::test_a_span_carries_only_attributes_with_values

#### Scenario: the spans of a run carry its run identifier

- GIVEN a run identifier in the event context of a resolution
- WHEN the dependency is resolved with the plugin registered
- THEN each span the resolution produces MUST hold `di.run_id` with that identifier
- Acceptance:
  tests/unit/di_effect_observability/test_opentelemetry.py::test_an_injector_run_gives_nested_spans_with_its_run_id

### Requirement: Telemetry Reaches An OTLP Receiver

An application that configures an OTLP exporter MUST receive the plugin's spans and metrics, with
`di.run_id` on the spans of a run that has one.

#### Scenario: telemetry reaches an OTLP receiver over HTTP

- GIVEN an OTLP receiver over HTTP that writes what it receives to a file
- WHEN an application that exports to it resolves dependencies with the plugin registered
- THEN the file MUST hold the `di.resolve.<dependency>` spans with `di.run_id` and the plugin's
  metrics by name
- Acceptance:
  tests/integration/di_effect_observability/test_otlp_export.py::test_the_plugin_exports_its_spans_and_metrics_to_an_otlp_receiver

#### Scenario: telemetry reaches a Collector

- GIVEN an OpenTelemetry Collector that receives OTLP over HTTP and writes what it receives to a
  file
- WHEN an application that exports to it resolves dependencies with the plugin registered
- THEN the file MUST hold the `di.resolve.<dependency>` spans with `di.run_id` and the plugin's
  metrics by name
- Acceptance:
  tests/services/telemetry/test_collector.py::test_the_spans_of_a_run_carry_the_run_id_of_its_lineage_event
