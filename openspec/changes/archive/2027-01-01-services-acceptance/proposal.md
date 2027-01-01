# Proposal: The Full Proof Runs the Service Tests

## Why

The deep retrospective of 2026-12-31 names one gap in the repository's checks: the service
tests under `tests/services` run only when a person runs the `services` Nox session on this
host. Neither the full proof nor CI runs them, so a regression in a connector, the quant daily
example or the OpenTelemetry plugin against the started Compose stacks is found only when
someone remembers to run the session. The owner chose on 2027-01-01 to wire the service tests
into a check.

## What Changes

- Declare a `services-acceptance` gate in `.ethos/profile.toml` that runs the `services` Nox
  session over its default paths (`tests/services/connectors`, `tests/services/e2e`,
  `tests/services/telemetry`) with the online network policy and the 1800-second timeout.
- Add the gate to the proof's gate list, and a unit test that pins the declared gate.
- Record the decision in DR-0110, update the `repository-checks` spec, CONTRIBUTING, the tools
  README and the decisions index.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-checks`: the full proof runs the service tests.

## Impact

- `.ethos/profile.toml`, `tests/unit/repository/test_proof_gates.py`.
- `docs/decisions/dr-0110-services-acceptance.md` (new), `docs/decisions/README.md`,
  `CONTRIBUTING.md`, `tools/README.md`.
- `openspec/changes/services-acceptance/` (this change).
- Out of scope: the opt-in service test paths (`tests/services/openmetadata`,
  `tests/services/gateway`, `tests/services/governance`, `tests/services/heavy`), which stay
  manual; running the proof or the service tests in CI; a scheduled task.
