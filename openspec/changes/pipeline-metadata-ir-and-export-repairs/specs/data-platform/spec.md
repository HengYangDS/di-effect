## RENAMED Requirements

- FROM: `### Requirement: Generic Multi-Source Fusion and Substrait Support`
- TO: `### Requirement: Generic Multi-Source Fusion`

## MODIFIED Requirements

### Requirement: Generic Multi-Source Fusion

Multi-source CDC fusion MUST support an arbitrary number of input sources.

#### Scenario: Generic Source Fusion Verification

- GIVEN three distinct row sets (RDBMS, CSV, API)
- WHEN `build_fused_cdc_payload` is called
- THEN the resulting payload MUST include events from all three sources correctly merged by
  timestamp
