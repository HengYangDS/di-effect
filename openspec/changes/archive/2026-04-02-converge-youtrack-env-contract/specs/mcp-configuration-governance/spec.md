# Delta for mcp-configuration-governance

______________________________________________________________________

## ADDED Requirements

### Requirement: YouTrack MCP Projections Reuse The Canonical Env Contract

Tracked YouTrack MCP template variables, local env projections, and shared example payloads MUST
reuse the canonical YouTrack env contract instead of duplicating server-local YouTrack env
passthrough fields or string-concatenated endpoint derivation.

#### Scenario: local env sync derives canonical YouTrack aliases

- GIVEN repo-local env sync needs `YOUTRACK_MCP_URL` and `YOUTRACK_MCP_AUTH_HEADER`
- WHEN it derives those alias values for local tooling
- THEN it MUST use the shared YouTrack env resolver
- AND the rendered aliases MUST match the canonical local port contract

#### Scenario: shared YouTrack MCP payloads do not duplicate local passthrough env

- GIVEN maintainers sync the tracked MCP catalog, pkgdata overlay, or example JSON payloads for
  the shared YouTrack server
- WHEN those payloads are rendered
- THEN the YouTrack endpoint and authorization header MUST stay in the launcher args
- AND redundant server-local `env` passthrough fields for the same values MUST NOT be emitted
