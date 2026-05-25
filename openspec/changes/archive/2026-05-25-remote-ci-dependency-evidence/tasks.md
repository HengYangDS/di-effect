# Tasks: Remote CI Dependency Evidence

---

## Status

- State: archived
- Progress: 18/18 completed
- Last Updated: 2026-05-25

---

## 1. Implementation

- [x] Extend remote CI evidence parsing for dependency/runtime residuals.
- [x] Preserve scheduler residual behavior.
- [x] Add focused unit coverage for positive and closed dependency residual rows.
- [x] Add focused unit coverage for hosted OpenSpec MCP smoke timeout residual rows.
- [x] Add phase-specific MCP smoke timeout diagnostics.
- [x] Scope hosted OpenSpec MCP smoke to the OpenSpec service and retain smoke logs as CI artifacts.

## 2. Skill And Spec Surfaces

- [x] Add a CI runtime parity proof case for hosted dependency-fetch residuals.
- [x] Add a CI runtime parity proof case for hosted MCP smoke timeout residuals.
- [x] Update CI runtime parity reference guidance with the retained evidence shape.
- [x] Add the live `agent-surface-contracts` scenario and matching change delta.
- [x] Add the live `proof-lane-execution` scenario and matching change delta.

## 3. Validation

- [x] Run focused unit tests for skill evidence.
- [x] Run focused unit tests for MCP smoke diagnostics and CI template assertions.
- [x] Run hosted CI template sync check.
- [x] Run `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- [x] Validate and archive the OpenSpec change.
- [x] Run local OpenSpec MCP smoke.
- [x] Run changed-scope policy before closeout.
