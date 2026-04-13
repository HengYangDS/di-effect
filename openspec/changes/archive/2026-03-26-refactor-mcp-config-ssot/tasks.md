# Tasks: Refactor MCP Configuration SSOT

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-26

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions and phased migration posture.

______________________________________________________________________

## Implementation

- [x] 1.1 Add tracked MCP target rules under `.config/tooling/mcp/targets.toml`.
- [x] 1.2 Route AI, Junie, and repo-local MCP payload sanitization through target rules.
- [x] 1.3 Introduce `catalog.toml` and move concrete component/server ownership out of
  `assembly.toml`.
- [x] 1.4 Replace implicit component override order with explicit catalog-driven export
  selection and materialized overlay generation.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit tests for MCP target-rule loading and local-client
  sanitization.
- [x] 2.2 Add repo-local validation that fails when target/catalog SSOT files drift from
  rendered MCP behavior.
- [x] 2.3 Re-run MCP doctor and smoke flows after catalog migration and update archive
  readiness evidence.
