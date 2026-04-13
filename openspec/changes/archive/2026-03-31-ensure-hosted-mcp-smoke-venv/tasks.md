# Tasks: Ensure hosted MCP smoke venv

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm hosted smoke already has a repo-bootstrapped wrapper on current `dev`.
- [x] 0.2 Route the remaining preparation fix to `proof-lane-execution` instead of inventing a new
  MCP or runtime capability.

______________________________________________________________________

## Implementation

- [x] 1.1 Sync repo-local MCP config before hosted OpenSpec-sensitive smoke execution.
- [x] 1.2 Require hosted smoke to ensure the MCP venv for both config sync and smoke execution and
  consume the tracked repo-local MCP config file directly.
- [x] 1.3 Update CI template consistency policy and targeted tests for the prepared hosted-smoke
  contract.

______________________________________________________________________

## Validation

- [x] 2.1 Run `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`.
- [x] 2.2 Run targeted CI-template and command-surface validation without the repo-wide coverage
  gate.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after hosted smoke preparation is integrated and verified.
