# Delta for runtime-readiness

______________________________________________________________________

## ADDED Requirements

### Requirement: YouTrack Runtime Readiness Uses One Canonical Env Resolver

Local YouTrack runtime readiness, env overlay loading, and proof scripts MUST resolve canonical
base URL, MCP URL, auth header, and runtime endpoint details through one shared typed YouTrack env
resolver.

#### Scenario: local loopback drift normalizes to the canonical tracked port

- GIVEN local YouTrack env inputs include `DI_EFFECT_YOUTRACK_PORT=8080`
- AND one local base URL or MCP URL still points at `localhost:8081`
- WHEN the shared YouTrack env resolver normalizes the env payload
- THEN it MUST treat `8080` as the canonical local runtime port
- AND it MUST return canonical local base and MCP URLs rooted at `8080`

#### Scenario: runtime probes consume typed YouTrack runtime details

- GIVEN a runtime probe, bootstrap path, or proof script needs the effective local YouTrack
  endpoint
- WHEN it resolves YouTrack runtime details
- THEN it MUST consume the shared typed YouTrack env config
- AND it MUST NOT reconstruct the endpoint contract through a separate script-local parser

#### Scenario: placeholder token and URL values still allow MCP-derived fallback

- GIVEN a YouTrack env payload contains placeholder token or base URL values
- AND MCP auth or MCP URL inputs contain concrete values
- WHEN the shared resolver is asked to apply fallback behavior
- THEN it MUST derive the missing token or base URL before canonicalization
- AND it MUST report whether fallback materially changed the env payload
