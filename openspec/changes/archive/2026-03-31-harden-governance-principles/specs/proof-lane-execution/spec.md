# Delta for proof-lane-execution

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Universal Gate Supports Explicit Fast-Fail Execution

The repository-local universal gate MUST remain observe-only by default, MUST execute selected
proof-set commands only when an operator explicitly passes `--execute`, and MUST surface selected
governing principles in plan and run telemetry for both modes.

#### Scenario: plan and run telemetry retain selected principles

- GIVEN an operator runs `python -m scripts.run.run_universal_gate --stage commit system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml`
- WHEN the universal gate compiles its observe-mode plan or appends run telemetry
- THEN the plan MUST include selected `principles` and `summary.principleCount`
- AND plan telemetry MUST record `principleIds`
- AND run telemetry MUST record `principleCount` whether the gate stays observe-only or executes

### Requirement: Universal Gate Report Summarizes Execution Breakdown

The repository MUST provide a derived universal-gate summary report that aggregates existing
`universal_gate.plan` and `universal_gate.run` telemetry into operator-readable execution,
routing, and tightening signals.

#### Scenario: report summarizes principle frequency and uniqueness

- GIVEN universal-gate plan telemetry records selected `principleIds`
- WHEN `python -m scripts.maintenance.generate_universal_gate_report` builds the summary report
- THEN it MUST emit principle frequency rows and a unique principle count in JSON and Markdown
- AND the rendered report MUST expose the observed top principles without changing proof routing or
  verdicts
