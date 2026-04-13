# Output Governance Specification

______________________________________________________________________

## Purpose

Canonical human-and-agent report structure for governed multi-line output surfaces.

______________________________________________________________________

## Requirements

### Requirement: Governed Reports Use One Canonical Section Hierarchy

Governed multi-line CLI, MCP, doctor, agent, and check-script reports MUST be defined as one
canonical report payload with a title, an optional summary, and ordered titled sections so human
screen output and agent-facing metadata stay aligned.

#### Scenario: shared check reporting reuses the same section payload

- GIVEN a check helper builds a failure or usage report
- WHEN it renders human-facing text and emits the governed report
- THEN it MUST derive the human report from the same ordered section payload it passes to the
  output transport
- AND the section payload MUST preserve section titles plus structured rows, body lines, or bullets

#### Scenario: command surfaces do not build a second agent projection

- GIVEN a CLI, doctor, resource, or MCP command emits a governed multi-line report
- WHEN it calls the shared report transport
- THEN it MUST pass one canonical section tree for both human rendering and structured metadata
- AND it MUST identify the report with stable `report_type` and `report_title` fields

### Requirement: Governed Report Transport Preserves Human Text And Adds Metadata Additively

The governed report transport MUST preserve human-facing multi-line report text in plain terminal
mode and MUST add structured report metadata only as additive fields when JSON logging is enabled.

#### Scenario: plain terminal mode writes the exact report text

- GIVEN JSON logging is disabled
- AND a governed multi-line report is emitted through the shared report transport
- WHEN the transport writes to the target stream
- THEN it MUST write the rendered report directly
- AND it MUST NOT re-wrap the report line-by-line with extra log prefixes or synthetic framing

#### Scenario: JSON logging carries the governed report metadata

- GIVEN JSON logging is enabled
- AND a governed report includes canonical section content and an optional summary
- WHEN the shared transport emits the report
- THEN the emitted structured fields MUST include `report_type`, `report_title`, and
  `report_sections`
- AND the emitted structured fields MUST include `report_summary` when a summary is present
- AND the human-readable report message body MUST remain present in the transport payload

#### Scenario: regression proofs treat additive report metadata as additive

- GIVEN a governed check-script regression test captures `emit_report(...)` keyword arguments
- WHEN the transport includes required additive metadata for the emitted report
- THEN the proof MUST assert required fields such as `report_type`, `report_title`,
  `report_sections`, and `level`
- AND the proof MUST NOT require the keyword-argument mapping to equal a smaller legacy subset

#### Scenario: representative output proofs target the current execution surface

- GIVEN a governed check-script output regression test exercises the section-governance report flow
- WHEN internal helper wiring changes during output-surface refactors
- THEN the proof MUST keep invoking the current section-governance execution surface
- AND it MUST use the stable shared policy, target, and result models instead of removed private
  helper aliases

#### Scenario: report-only and governance checks accept additive metadata without rewriting their text contract

- GIVEN a governed check-script regression test exercises a report-only failure helper such as lock
  marker validation, pyproject layout drift detection, ADR governance, artifact path default
  validation, CLI wiring governance, or branch-promotion enforcement
- WHEN the shared output transport adds structured report metadata to the emitted kwargs
- THEN the proof MUST keep asserting the rendered report text contract
- AND it MUST treat the additive `report_*` metadata as required fields rather than as a failure
  caused by unexpected extra kwargs

### Requirement: Governance Reflection Projects Active Routing Kernel Signals

Governance reflection reports MUST project active change subject, reuse, and routing-governance
findings from the same routed proposal surface instead of inventing a separate reporting dialect.

#### Scenario: reflection report includes active subject and reuse projections

- GIVEN active change routing entries exist in the current workspace
- WHEN the governance reflection report is generated
- THEN the report MUST include active change subject and reuse sections derived from those entries
- AND the machine-readable payload MUST carry the same projections

#### Scenario: reflection report carries active governance findings without a second report plane

- GIVEN active routing governance findings exist for the current workspace
- WHEN the governance reflection report is generated
- THEN the report MUST include those findings in both human and machine output
- AND the repository MUST NOT require a separate standalone meta-governance report for the same
  signals
