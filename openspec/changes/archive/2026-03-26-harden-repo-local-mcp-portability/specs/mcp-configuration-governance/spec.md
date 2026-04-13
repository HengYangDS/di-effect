# Delta for MCP Configuration Governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Tracked Repo-Local MCP Projections Stay Portable

The repo-local MCP sync flow MUST write `.ai/mcp/mcp.json` as a portable, secret-safe
projection of the rendered local-client payload.

#### Scenario: Repo-local sync rewrites repo-owned local state into portable tracked output

- GIVEN repo-local MCP rendering resolves repo-root absolute command paths, repo-root
  absolute argument paths, repo-root absolute environment path values, and direct env
  secret values from local tooling env
- WHEN `scripts.sync.sync_local_mcp_config` writes `.ai/mcp/mcp.json`
- THEN repo-owned path values MUST be rewritten to repo-relative slash-separated tokens
- AND direct env keys owned by the MCP template contract MUST be replaced with tracked
  example-safe values rather than live local credentials
- AND non-repo external path values MAY remain unchanged
- AND the resulting projection MUST remain runnable from the repository root by the
  repo-local MCP flows

#### Scenario: Portability normalization preserves tracked local-client adaptation

- GIVEN target adaptation has already removed incompatible servers and replaced semantic
  memory with the tracked local-client fallback
- WHEN repo-local portability normalization runs
- THEN it MUST preserve the adapted server set
- AND it MUST NOT reintroduce removed servers
- AND it MUST NOT restore semantic-memory-only env overrides
