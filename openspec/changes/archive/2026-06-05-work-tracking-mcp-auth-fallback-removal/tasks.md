# Tasks: work-tracking-mcp-auth-fallback-removal

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-05

---

## Implementation

- [x] Remove the retired MCP auth-token fallback option from work-tracking CLI surfaces.
- [x] Remove the dead fallback parameter from env helpers and provider-readiness calls.
- [x] Remove fallback profile defaults, report inputs, and command-argument projection.
- [x] Remove active migration-guide wording for the retired flag.
- [x] Extend residue-boundary for retired MCP auth-token fallback markers.
- [x] Add focused tests for env args, provider status, help output, and residue detection.
- [x] Update live and archived OpenSpec evidence for the new boundary.
