# Tasks: Converge YouTrack Env Contract

______________________________________________________________________

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-04-02

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Route the work to existing `runtime-readiness` and `mcp-configuration-governance`
  capabilities instead of creating a new capability.
- [x] 0.2 Confirm the change stays inside YouTrack env normalization, local runtime readiness, and
  MCP configuration convergence.
- [x] 0.3 Record the typed-config boundary and local default-port decision in the design artifact.

______________________________________________________________________

## Implementation

- [x] 1.1 Add a typed YouTrack env config payload plus a single public resolver surface in
  `di_effect_tooling.work_tracking.env_contract`.
- [x] 1.2 Switch provider status, runtime env overlay loading, runtime probes, bootstrap flows, and
  the YouTrack channel POC to the shared resolver.
- [x] 1.3 Switch MCP template env rendering and local env sync to the shared resolver instead of
  string-concatenated alias derivation.
- [x] 1.4 Converge tracked local defaults, examples, packaged MCP payloads, and operator docs on
  the canonical local `8080` YouTrack contract.
- [x] 1.5 Update unit coverage for local `8081 -> 8080` normalization and typed-config status
  reporting.
- [x] 1.6 Keep MCP template env path normalization compatible with the current `dev` helper layout
  while retaining the public `di_effect_tooling.mcp.runtime.template_env` surface.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted lint/format fixes required by the touched Python modules.
- [x] 2.2 Run the worktree regression suite for the touched tooling, script, and CLI surfaces.
- [x] 2.3 Archive the change after integration and live spec synchronization.
