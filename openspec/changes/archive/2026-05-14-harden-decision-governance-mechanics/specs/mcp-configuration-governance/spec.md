# Delta for mcp-configuration-governance

---

## ADDED Requirements

### Requirement: Repo-Local MCP Target Discovery Is Render-Free

Repo-local MCP tooling MUST be able to discover the config target paths for one checkout without
rendering MCP payloads.

#### Scenario: target path discovery avoids payload rendering

- GIVEN post-create or closeout tooling only needs repo-local MCP config target paths
- WHEN it asks the repo-local MCP projection module for those paths
- THEN the module MUST resolve the same explicit and default target specs used by sync flows
- AND it MUST deduplicate repeated target paths
- AND it MUST NOT invoke MCP payload rendering or payload sanitization
