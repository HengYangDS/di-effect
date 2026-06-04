# Delta for mcp-configuration-governance

---

## ADDED Requirements

### Requirement: MCP Catalog Package Pins Track Registry-Compatible Latest Stable

Tracked MCP catalog package pins MUST use current stable package versions that are compatible with
their launcher type, and generated pkgdata and example overlays MUST remain projections of the
catalog SSOT.

#### Scenario: npm-backed MCP server pins are current

- GIVEN a tracked MCP server uses `npx` with an explicit package version
- WHEN maintainers refresh MCP package pins
- THEN the catalog version MUST match the current stable npm registry version unless a documented
  compatibility exception applies
- AND generated pkgdata and example overlays MUST contain the same package version

#### Scenario: uvx-backed MCP server pins are current

- GIVEN a tracked MCP server uses `uvx` with an exact Python package version
- WHEN maintainers refresh MCP package pins
- THEN the catalog version MUST match the current stable PyPI version unless a documented
  compatibility exception applies
- AND generated pkgdata and example overlays MUST contain the same package version
