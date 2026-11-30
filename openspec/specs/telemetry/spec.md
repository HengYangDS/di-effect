# telemetry Specification

## Purpose

Telemetry of the `di-effect-observability` hook plugins: the OpenTelemetry spans and metrics of
resolutions, computations and scopes, how they nest, and their export over OTLP to a receiver.
Exporters and providers stay the application's to configure.

## Requirements

### Requirement: The OpenTelemetry Plugin Emits Nested Spans Once The SDK Is Installed

The OpenTelemetry plugin of `di-effect-observability` MUST be active whenever the OpenTelemetry API
and SDK are installed, whether or not the application imported their modules first, and a
dependency resolved inside another's resolution or inside a scope MUST be a child of that span.
Exporters stay the application's to configure.

#### Scenario: nested spans with the SDK's own exporter

- GIVEN the OpenTelemetry SDK with an in-memory span exporter configured by the application
- WHEN a dependency that needs another dependency is resolved with the plugin registered
- THEN the exporter MUST hold two spans, the inner one a child of the outer one in the same trace
- AND no span MUST hold an attribute whose value is empty

### Requirement: Spans Keep Their Events And Carry Only Values

The plugin MUST record the slow-dependency event before the span ends, MUST omit an attribute that
has no value, and MUST put `di.run_id` on a span whose run has one.

#### Scenario: a slow dependency keeps its event

- GIVEN a slow-dependency threshold below the time that a resolution takes
- WHEN the dependency is resolved
- THEN its span MUST hold the `slow_dependency` event

### Requirement: Telemetry Reaches An OTLP Receiver

An application that configures an OTLP exporter MUST receive the plugin's spans and metrics, with
`di.run_id` on the spans of a run that has one.

#### Scenario: telemetry reaches a Collector

- GIVEN an OpenTelemetry Collector that receives OTLP over HTTP and writes what it receives to a file
- WHEN an application that exports to it resolves dependencies with the plugin registered
- THEN the file MUST hold the `di.resolve.<dependency>` spans with `di.run_id` and the plugin's
  metrics by name
