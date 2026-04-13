# Delta for mcp-configuration-governance

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Packaged Component Overlays Are Generated

Tracked packaged MCP component overlays MUST be materialized from the catalog SSOT rather
than hand-maintained as an independent truth surface.

#### Scenario: generated YouTrack shared overlays keep one transport shape

- GIVEN the tracked MCP catalog declares the shared YouTrack component overlay
- WHEN maintainers sync packaged and example YouTrack shared MCP payloads
- THEN the generated `mcp-remote` args MUST carry the canonical `YOUTRACK_MCP_URL`
- AND the Authorization header MUST be passed through the explicit `--header` arg
- AND the generated payload MUST NOT duplicate the same YouTrack transport values under an `env` block

### Requirement: Tracked Repo-Local MCP Projections Stay Portable

The repo-local MCP sync flow MUST write `.ai/mcp/mcp.json` as a portable, secret-safe
projection of the rendered local-client payload.

#### Scenario: repo-local YouTrack template rendering prefers tracked local env values

- GIVEN tracked repo-local tools env files define YouTrack runtime values
- AND the ambient process environment still carries stale YouTrack aliases
- WHEN MCP template rendering resolves the repo-local YouTrack transport mapping
- THEN the rendered payload MUST prefer the tracked repo-local YouTrack values for YouTrack-specific keys
- AND local sanitization MUST keep the explicit transport args
- AND local sanitization MUST NOT restore a duplicated YouTrack `env` transport block
