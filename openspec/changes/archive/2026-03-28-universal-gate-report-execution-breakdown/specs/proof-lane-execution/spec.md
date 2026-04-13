# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Universal Gate Report Summarizes Execution Breakdown

The repository MUST provide a derived universal-gate summary report that aggregates existing
`universal_gate.plan` and `universal_gate.run` telemetry into operator-readable execution,
routing, and tightening signals.

#### Scenario: report aggregates run and plan telemetry into JSON and Markdown views

- GIVEN universal-gate telemetry contains `universal_gate.run` and `universal_gate.plan` rows
- WHEN `python -m scripts.maintenance.generate_universal_gate_report` builds the summary report
- THEN it MUST emit one machine-readable JSON summary and one Markdown summary
- AND the summaries MUST include total run counts, source breakdown, stage breakdown, and failure
  reasons
- AND the summaries MUST include frequency rows for claims, proof sets, projections, and
  construction sets observed in plan telemetry

#### Scenario: report derives tightening cues from observed proof planning

- GIVEN universal-gate plan telemetry records proof-set selection across multiple stages or sources
- WHEN the summary report is generated
- THEN it MUST emit tightening cues keyed by proof-set identity
- AND each tightening cue MUST include planned run count, earliest observed stage, and the observed
  source set
- AND the report MUST remain descriptive telemetry output rather than silently changing proof
  routing or execution behavior
