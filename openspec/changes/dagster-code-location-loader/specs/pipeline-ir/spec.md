# Spec Delta

## Purpose

A workspace that names the examples' Dagster module without an attribute is loaded by Dagster's own
autodiscovery, which refuses a module that binds more than one definitions object; the proof must
load the module that way, not only check an object handed to Dagster.

## MODIFIED Requirements

### Requirement: A Dagster Projection Loads In Dagster

The definitions that the Dagster projection emits SHALL be accepted by the locked Dagster release:
an event sensor MUST name its job exactly once, and the examples' Dagster code location MUST load
with every job, schedule and sensor that its projections declare, also when Dagster's own loader
imports it without naming an attribute. The proof MUST load that code location in Dagster itself,
through Dagster's loader as a workspace does, not only through a double of its SDK or a check of an
object handed to Dagster.

#### Scenario: The code location loads with its sensor

- **WHEN** the examples' Dagster code location is imported with the locked Dagster release installed
- **THEN** it loads without a definition error, and its definitions list the hot path's event
  sensor, the archive's export and reconcile jobs and the daily schedules

#### Scenario: A sensor names its job once

- **WHEN** an event-triggered pipeline is projected into Dagster definitions
- **THEN** its sensor is given the projected job as its one target and no job name beside it

#### Scenario: Dagster loads the module without an attribute

- **WHEN** Dagster's own validation command loads the examples' Dagster module as a code location
  without naming an attribute
- **THEN** it finds exactly one definitions object in the module and reports the code location as
  valid
