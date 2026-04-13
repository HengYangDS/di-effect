# Tasks: Speed up compat import runtime

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-03-28

______________________________________________________________________

## Completed Work

______________________________________________________________________

## 1. Change Preparation

- [x] 1.1 Route the optimization to `proof-lane-execution` and confirm scope boundaries.
- [x] 1.2 Add proposal, design, and delta spec artifacts for the runtime change.

______________________________________________________________________

## 2. Implementation

- [x] 2.1 Add policy-derived source short-circuiting and gated inline payload discovery.
- [x] 2.2 Consolidate repeated AST walks while preserving existing compat-import findings.

______________________________________________________________________

## 3. Verification

- [x] 3.1 Run targeted pytest, Ruff, repeated direct timing, and policy validation for the updated
  checker.
