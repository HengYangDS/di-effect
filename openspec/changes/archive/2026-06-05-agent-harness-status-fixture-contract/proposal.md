# Change: agent-harness-status-fixture-contract

## Why

The agent harness status report uses the same surface-map validator as the production harness map.
After external harness references gained mandatory `observed_date` validation, the status-report
unit fixture no longer represented a valid open-residue map. That caused the report to exercise the
invalid-map path instead of proving the open-residue projection contract.

## What Changes

- Align the status-report fixture external reference rows with the harness surface-map contract by
  including `observed_date`.
- Specify that status-report proof fixtures must satisfy external-reference validation when they
  claim to exercise a valid open-residue map.

## Out Of Scope

- No relaxation of harness map validation.
- No new harness authority or runtime state.
