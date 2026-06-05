## MODIFIED Requirements

### Requirement: Compatibility-Provider Runtime Readiness Uses One Canonical Env Resolver

Local compatibility-provider runtime readiness, env overlay loading, and proof scripts MUST resolve
canonical base URL, MCP URL, auth header, and runtime endpoint details through one shared typed
compatibility-provider env resolver.

#### Scenario: env overlay resolution does not preserve retired MCP-derived fallback

- GIVEN work-tracking provider readiness, projection, reconciliation, control-plane lock, or
  problem-triggered acceptance loads provider environment values
- WHEN the work-tracking env overlay resolver builds the effective environment
- THEN only process environment values and the selected env-file overlay MUST contribute provider
  values
- AND command surfaces, profile defaults, report inputs, and env helpers MUST NOT preserve the
  retired MCP auth-token fallback control
- AND fallback metadata MUST report no token or URL fallback was applied

## REMOVED Requirements

### Requirement: Compatibility-Provider Runtime Readiness Uses One Canonical Env Resolver

- Reason: The MCP-derived provider fallback path is retired; work-tracking env resolution now uses
  only process env plus selected env-file overlays.
- Migration: Use `env overlay resolution does not preserve retired MCP-derived fallback` as the
  current runtime-readiness scenario. The removed scenario title was
  `placeholder token and URL values still allow MCP-derived fallback`.
