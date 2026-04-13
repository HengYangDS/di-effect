# Tasks: Canonicalize YouTrack Env Contract

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-02

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Route the behavior change to `runtime-readiness` and
  `mcp-configuration-governance`.
- [x] 0.2 Limit the slice to the canonical YouTrack env and MCP transport contract.

______________________________________________________________________

## Implementation

- [x] 1.1 Add one shared typed YouTrack env config helper for canonical local URL, MCP URL, auth,
  and runtime endpoint resolution.
- [x] 1.2 Update work-tracking runtime env loading, provider status, and runtime probes to use the
  canonical helper.
- [x] 1.3 Update MCP template rendering, generated shared overlays, and local sync helpers to use
  the canonical YouTrack transport values.
- [x] 1.4 Add targeted unit coverage for canonicalized YouTrack env and MCP rendering behavior.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit tests for MCP config rendering, work-tracking env canonicalization,
  runtime probes, and sync helpers.
- [x] 2.2 Close out the task branch through `integration/dev` and archive the OpenSpec change after
  local closure is complete.
