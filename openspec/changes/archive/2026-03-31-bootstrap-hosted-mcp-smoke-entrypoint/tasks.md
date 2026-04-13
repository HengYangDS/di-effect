# Tasks: Bootstrap hosted MCP smoke entrypoint

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the hosted MCP smoke fix no longer has an active change owner on current `dev`.
- [x] 0.2 Route the behavior change to `proof-lane-execution` instead of inventing a new runtime or
  MCP capability.

______________________________________________________________________

## Implementation

- [x] 1.1 Add a repo-bootstrapped `scripts.run.run_mcp_smoke` wrapper for hosted CI use.
- [x] 1.2 Route GitHub Actions and GitLab CI OpenSpec-sensitive smoke snippets through the wrapper.
- [x] 1.3 Update CI template consistency policy and targeted tests for the hosted wrapper contract.

______________________________________________________________________

## Validation

- [x] 2.1 Run `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`.
- [x] 2.2 Run targeted script and template unit tests without the repo-wide coverage gate.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the hosted MCP smoke wrapper is integrated and verified.
