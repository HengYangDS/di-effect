# data-platform Specification

## Purpose

TBD: created by archiving change `data-platform-stage-2`. Update this Purpose section after archive
review completes.

---

## Requirements

### Requirement: REQ-PIT-001

The platform MUST support point-in-time recovery.

#### Scenario: recover-point-in-time

- When a series of CDC events are recorded in the chronicle.
- Then the platform MUST be able to recover the state of any dataset at a specific PIT.
- And the recovered state MUST match the expected state at that timestamp.

### Requirement: Generic Multi-Source Fusion and Substrait Support

Multi-source CDC fusion MUST support an arbitrary number of input sources. DuckDB execution adapter
MUST support a subset of Substrait logical plans for IR-first execution.

#### Scenario: Generic Source Fusion Verification

- GIVEN three distinct row sets (RDBMS, CSV, API)
- WHEN `build_fused_cdc_payload` is called
- THEN the resulting payload MUST include events from all three sources correctly merged by
  timestamp
