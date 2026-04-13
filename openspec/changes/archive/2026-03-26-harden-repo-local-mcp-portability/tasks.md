# Tasks: Harden Repo-Local MCP Portability

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-26

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the scope is limited to the tracked repo-local MCP projection.
- [x] 0.2 Route the change to the live `mcp-configuration-governance` capability.
- [x] 0.3 Record why repo-relative output is preferred over non-runnable sample markers.

______________________________________________________________________

## Implementation

- [x] 1.1 Normalize repo-root absolute command and argument values in repo-local MCP sync
  output.
- [x] 1.2 Normalize repo-root absolute environment path values, including `PYTHONPATH`,
  into repo-relative tokens when safe.
- [x] 1.3 Replace direct secret-bearing MCP env keys in the tracked repo-local projection
  with safe example values from the tracked MCP/env contract.
- [x] 1.4 Add focused regression coverage for repo-local MCP portability normalization.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted tests and lint checks for the repo-local MCP sync helper.
- [x] 2.2 Re-run full policy after regenerating `.ai/mcp/mcp.json`.
- [x] 2.3 Archive the change once the implementation commit is merged and the live
  baseline is accepted.
