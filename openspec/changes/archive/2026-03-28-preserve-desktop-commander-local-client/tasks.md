# Tasks: Preserve Desktop Commander for Local-Client MCP Targets

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-03-28

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Route the behavior change to `mcp-configuration-governance`.
- [x] 0.2 Record why `desktop-commander` must remain in local-client MCP configs.

______________________________________________________________________

## Implementation

- [x] 1.1 Remove the tracked local-client rule that drops `desktop-commander`.
- [x] 1.2 Update MCP contract validation to require `desktop-commander` preservation.
- [x] 1.3 Update install/sync expectations and unit tests for the new local-client output.
- [x] 1.4 Refresh the tracked repo-local `.ai/mcp/mcp.json` projection.
- [x] 1.5 Ignore shutdown-only broken-resource errors after successful desktop-commander smoke
  handshakes.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted MCP unit tests covering target adaptation, install, sync, and render
  contract behavior.
- [x] 2.2 Run the repo-local MCP sync plus render-contract validation after the rule change.
- [x] 2.3 Refresh AI and Junie MCP configs and verify `desktop-commander` is present in both.
- [x] 2.4 Reproduce the desktop-commander smoke false negative and verify the narrowed shutdown
  exception handling removes it.
