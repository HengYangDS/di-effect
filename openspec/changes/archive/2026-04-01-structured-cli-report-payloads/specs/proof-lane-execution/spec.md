# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Governed CLI Reports Share Structured Section Payloads

Governed CLI report surfaces MUST preserve their canonical human-readable rendering while emitting
stable structured report metadata from the same section payload contract whenever the shared output
adapter carries machine-readable fields.

#### Scenario: check usage output keeps text and structured metadata aligned

- GIVEN a check script emits a usage/help report through `emit_check_usage(...)`
- WHEN the report is built
- THEN the rendered human-facing text MUST come from the shared section payload contract
- AND the emitted report metadata MUST include a stable report type, title, and section payloads

#### Scenario: check failure output keeps text and structured metadata aligned

- GIVEN a check script emits a failure report through `emit_check_failure_report(...)`
- WHEN the report is built from validation issues or remediation hints
- THEN the rendered human-facing text MUST come from the shared section payload contract
- AND the emitted report metadata MUST include `level = "error"`, `report_type = "check_failure"`,
  a stable report title, and structured section payloads

#### Scenario: MCP and resource reports reuse the same section payload contract

- GIVEN MCP CLI diagnostics or resource resolution commands emit human-facing reports
- WHEN those commands call the shared report adapter
- THEN they MUST reuse the shared section payload contract
- AND they MUST attach stable `report_sections` metadata instead of reconstructing sections from
  rendered text

#### Scenario: plain stream output stays human-readable

- GIVEN JSON logging is disabled
- WHEN `emit_report(...)` receives structured report metadata
- THEN the plain stream output MUST still emit only the canonical human-facing text
- AND the additional metadata MUST NOT be inlined into the human report body
