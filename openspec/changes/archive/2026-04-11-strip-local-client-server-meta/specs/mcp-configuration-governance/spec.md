# Delta for mcp-configuration-governance

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Target Adaptation Is Declarative

Target-specific MCP payload adaptation MUST be derived from tracked target rules instead
of hardcoded client-specific Python branches.

#### Scenario: Local clients apply tracked compatibility rules

- GIVEN a rendered MCP payload contains an incompatible semantic `memory` server, a
  fallback `memory-lite` server, and a `desktop-commander` server
- AND the concrete `memory` or `memory-lite` payloads may carry server-level `_meta`
- WHEN the payload is adapted for an AI, Junie, or equivalent local-client target
- THEN the adaptation flow MUST read the tracked target rules
- AND it MUST preserve `desktop-commander`
- AND it MUST replace semantic `memory` with the declared fallback server payload
- AND it MUST drop concrete server `_meta` keys from the adapted local-client payload
- AND the resulting mutation MUST be explainable from tracked config rather than hidden in
  Python-only branches

### Requirement: Tracked Repo-Local MCP Projections Stay Portable

The repo-local MCP sync flow MUST write `.ai/mcp/mcp.json` as a portable, secret-safe
projection of the rendered local-client payload.

#### Scenario: Portability normalization preserves tracked local-client adaptation

- GIVEN target adaptation has already preserved `desktop-commander`, replaced semantic
  `memory` with the tracked local-client fallback, and removed concrete server `_meta`
- WHEN repo-local portability normalization runs
- THEN it MUST preserve the adapted server set
- AND it MUST NOT reintroduce stripped server `_meta`
- AND it MUST NOT restore semantic-memory-only env overrides
