# Spec Delta

## ADDED Requirements

### Requirement: Dagster Loads The Examples' Code Location Without An Attribute

The examples' Dagster code location SHALL load through Dagster's own loader when a workspace names
its module without an attribute, and the proof MUST load it that way rather than only checking an
object handed to Dagster.

#### Scenario: Dagster loads the module without an attribute

- **WHEN** Dagster's own validation command loads the examples' Dagster module as a code location
  without naming an attribute
- **THEN** it finds exactly one definitions object in the module and reports the code location as
  valid
