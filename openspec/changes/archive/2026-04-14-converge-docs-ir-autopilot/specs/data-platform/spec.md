# Spec Delta: Data Platform

## Capability: `data-platform`

---

## ADDED Requirements

### Requirement: Generic Multi-Source Fusion and Substrait Support

Multi-source CDC fusion MUST support an arbitrary number of input sources. DuckDB execution adapter MUST support a subset of Substrait logical plans for IR-first execution.

#### Scenario: Generic Source Fusion Verification

- GIVEN three distinct row sets (RDBMS, CSV, API)
- WHEN `build_fused_cdc_payload` is called
- THEN the resulting payload MUST include events from all three sources correctly merged by timestamp
