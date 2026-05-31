# Delta for mcp-configuration-governance

---

## MODIFIED Requirements

### Requirement: Tracked Repo-Local MCP Projections Stay Portable

The repo-local MCP sync flow MUST write `.ai/mcp/mcp.json` as a portable, secret-safe projection of
the rendered local-client payload.

#### Scenario: cross-platform scans ignore ignored host-local client projections

- GIVEN ignored host-local client projection roots such as `.ai/`, `.junie/`, `.claude/`, `.codex/`,
  `.vscode/`, `.idea/`, and `.history/` may contain workstation-specific MCP or IDE payloads
- WHEN the cross-platform portability gate performs a full scan or evaluates explicit changed-scope
  candidates
- THEN files under those ignored host-local roots MUST be out of scan scope
- AND tracked MCP templates, package data, examples, and docs MUST remain in scan scope
