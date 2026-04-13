# Proposal: Universal gate report execution breakdown

______________________________________________________________________

## Why

The universal gate now emits structured routing and run telemetry, but the retained output is still
raw JSONL. That leaves one important governance gap: operators can collect the data, yet they still
have to inspect individual events to answer basic questions such as:

- which sources and stages exercise the universal gate most often;
- which proof sets or claims recur often enough to justify earlier tightening; and
- which failure reasons or execution gaps are accumulating over time.

Without a derived summary, telemetry remains technically present but operationally weak.

______________________________________________________________________

## What Changes

In scope:

- add a retained report generator that reads `universal_gate.plan` and `universal_gate.run`
  telemetry rows and emits JSON and Markdown summaries;
- summarize runs by source, stage, and failure reason plus plan frequencies for claims, proof sets,
  projections, and construction sets;
- derive lightweight tightening cues from observed proof-set planning without altering routing or
  execution; and
- add targeted regression coverage for summary aggregation and rendering behavior.

Out of scope:

- changing universal-gate routing semantics or proof-set selection;
- introducing new telemetry event families beyond the existing plan and run rows; and
- making report generation itself a blocking hook, CI, or profile-managed proof step.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=universal-gate telemetry can be materialized into JSON and
  Markdown execution-breakdown reports that summarize run outcomes, planned proof frequency, and
  tightening cues from existing plan and run events; facet:lifecycle=observability,validation;
  facet:surface=cli,telemetry; facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [scripts/maintenance/generate_universal_gate_report.py](../../../../scripts/maintenance/generate_universal_gate_report.py)
  - [scripts/run/run_universal_gate.py](../../../../scripts/run/run_universal_gate.py)
  - [tests/unit/scripts/test_generate_universal_gate_report.py](../../../../tests/unit/scripts/test_generate_universal_gate_report.py)
  - [tests/unit/scripts/test_run_universal_gate.py](../../../../tests/unit/scripts/test_run_universal_gate.py)
  - [openspec/specs/proof-lane-execution/spec.md](../../../specs/proof-lane-execution/spec.md)

- Interfaces, migrations, or operational risks:

  - this change adds a derived reporting surface only; it does not alter existing proof routing,
    caller defaults, or telemetry event contracts
