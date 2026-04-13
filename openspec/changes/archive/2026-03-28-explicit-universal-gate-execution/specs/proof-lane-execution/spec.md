# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Universal Gate Supports Explicit Fast-Fail Execution

The repository-local universal gate MUST remain observe-only by default and MUST execute selected
proof-set commands only when an operator explicitly passes `--execute`.

#### Scenario: default invocation remains observe-only

- GIVEN an operator runs `python -m scripts.run.run_universal_gate --stage commit system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml`
- WHEN the universal gate resolves the proof plan
- THEN it MUST emit deterministic routing and telemetry without executing proof-set commands
- AND the command MUST preserve the current observe-only default behavior

#### Scenario: explicit execution runs proof commands in deterministic order

- GIVEN an operator runs `python -m scripts.run.run_universal_gate --stage commit --execute system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml`
- WHEN the universal gate compiles proof-set commands for the selected claims
- THEN it MUST execute those proof commands in deterministic plan order
- AND each executed proof command MUST be recorded as execution telemetry distinct from plan compilation

#### Scenario: explicit execution fails fast on the first proof error

- GIVEN an executed proof-set command returns a non-zero exit status
- WHEN `run_universal_gate --execute` is delegating the compiled proof plan
- THEN the universal gate MUST stop on that first failing proof command
- AND the command MUST return a non-zero exit code to the caller
