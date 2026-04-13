# Tasks: Structured CLI report payloads

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the report contract gap is metadata reuse, not human-facing layout drift.
- [x] 0.2 Route the change to `proof-lane-execution` instead of creating a second CLI output
  contract.

______________________________________________________________________

## Implementation

- [x] 1.1 Add shared section payload helpers for governed CLI reports.
- [x] 1.2 Extend shared report emission so JSON mode can carry structured metadata without changing
  plain-text streams.
- [x] 1.3 Migrate check-reporting, MCP CLI, and resource command report surfaces onto the shared
  section payload contract.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted regression tests for output, MCP CLI, resources, and usage/help reports.
- [x] 2.2 Run the fast policy lane after the OpenSpec delta is in place.
- [x] 2.3 Keep check-script failure report proof aligned with the structured payload contract.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after it is merged and promoted.
