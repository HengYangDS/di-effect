# Spec Delta

## Purpose

A projection that the provider's own SDK refuses expresses nothing, so the definitions a projection
emits must load in that SDK, and the proof must observe them loading there.

## ADDED Requirements

### Requirement: A Dagster Projection Loads In Dagster

The definitions that the Dagster projection emits SHALL be accepted by the locked Dagster release:
an event sensor MUST name its job exactly once, and the examples' Dagster code location MUST load
with every job, schedule and sensor that its projections declare. The proof MUST load that code
location in Dagster itself, not only through a double of its SDK.

#### Scenario: The code location loads with its sensor

- **WHEN** the examples' Dagster code location is imported with the locked Dagster release installed
- **THEN** it loads without a definition error, and its definitions list the hot path's event
  sensor, the archive's export and reconcile jobs and the daily schedules

#### Scenario: A sensor names its job once

- **WHEN** an event-triggered pipeline is projected into Dagster definitions
- **THEN** its sensor is given the projected job as its one target and no job name beside it
