# Delta for mcp-configuration-governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Shared Desktop Commander Payloads Preserve Launcher Download Guards

The tracked MCP catalog and its generated shared overlays MUST preserve required
server-local launcher env for `desktop-commander` so local-client projections do
not depend on ambient host setup to suppress Puppeteer download behavior.

#### Scenario: shared desktop-commander overlays keep the guarded launcher env

- GIVEN the tracked MCP catalog defines the shared `desktop-commander` server
- WHEN maintainers sync the packaged shared overlay and generated example JSON
- THEN the generated payloads MUST preserve the tracked
  `PUPPETEER_SKIP_DOWNLOAD=1` env block for `desktop-commander`
- AND the generated payloads MUST keep the tracked launcher version aligned with
  the catalog-owned server definition

#### Scenario: local-client render preserves the desktop-commander download guard

- GIVEN a local-client MCP render includes the shared `desktop-commander` server
- WHEN the payload is rendered for an AI, Junie, or equivalent local-client
  target
- THEN target adaptation MUST preserve the tracked `desktop-commander` env block
- AND operators MUST NOT need a second host-local override just to suppress the
  Puppeteer download path for that shared server
